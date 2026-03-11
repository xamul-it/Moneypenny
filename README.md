# Executive Summary 
Implementare una **“AI segretaria” basata su GPT** e Nextcloud significa creare un sistema in cui l’utente parla in linguaggio naturale e l’agente (GPT) converte quelle richieste in operazioni di gestione su Nextcloud (Tasks, Calendario, Note). La soluzione architetturale proposta prevede: un **front-end conversazionale** (Custom GPT con Actions), un **backend orchestratore** con API (definite tramite OpenAPI), un **bridge Nextcloud** (che traduce in CalDAV/WebDAV/Notes), e un **scheduler** per i briefing automatici. In pratica:

- GPT interpreta il testo libero e produce **JSON strutturati** per azioni (es. `create_task`, `update_task`, `create_event`, `save_note`, `daily_briefing`), come mostrato negli esempi di schema seguente.
- Un backend riceve queste richieste e le traduce in chiamate a Nextcloud (usando CalDAV/VTODO per task, CalDAV/VEVENT per eventi, WebDAV/Notes per note). Lo schema degli endpoint OpenAPI (elencato sotto) definisce i percorsi, metodi e payload minimi.
- Sono definite **regole decisionali** per gestire scadenze rigide vs promemoria morbidi: ad esempio, frasi con data esplicita generano un VTODO con DUE, mentre un promemoria generico genera un VTODO “senza data” con un ALLARME a breve. Il campo `confidence` guida se creare subito un task o porlo in “inbox da rivedere”, applicando una logica di deduplicazione fuzzy.
- La conversazione naturale copre flussi come “**capture**” (inserimento di un nuovo impegno), **follow-up** (aggiustare data o priorità), **aggiornamento** (“sposta questo task”), **briefing** (report giornaliero delle attività aperte). Un prompt template giornaliero fa generare a GPT un briefing in linguaggio naturale riepilogativo.
- L’**architettura** prevede: GPT Actions (chat), il backend con API (orchestrator), il bridge che parla con Nextcloud, e un cron/scheduler che invoca le funzioni di briefing quotidiano. Un diagramma mermaid allegato illustra i componenti principali.
- Sul piano sicurezza: uso obbligatorio di **app password** Nextcloud (no credenziali admin), principio di **least privilege**, comunicazioni SSL, log delle azioni e consenso esplicito per scritture. Sono considerate anche policy GDPR per i dati trattati.
- Infine, un **piano di test e rollout**: divisione in MVP con fasi incremental (avvio semplice di capture+list/update, poi note/eventi, poi briefing/review). Tabelle riassuntive elencano endpoint e campi minimi.

Questa soluzione riesce a minimizzare la fatica dell’utente (nessuna compilazione manuale di calendari o scadenze) mentre sfrutta GPT per ragionare sul contesto e suonare i promemoria al momento giusto.

## 1. OpenAPI per Orchestrator 
Definiamo gli endpoint REST che il backend esporrà per la gestione di task, eventi e note. Ogni operazione chiave del sistema è un’azione esposta tramite API, che GPT può chiamare via *function/tool calling*. Lo schema minimo è:

- **POST /capture_item** – Registra un nuovo “impegno”.  
  **Request JSON**: { `title`, `description?`, `due_date?`, `due_in_days?`, `reminder?`, `soft_deadline?`, `source_text` }.  
  **Response**: 201 Created con `{ "task_id": "...", "status": "created" }` o 202 se “inbox”.  
- **GET /list_items** – Elenca task/eventi aperti (opz. filtri per data, area).  
  **Query params**: `?from=YYYY-MM-DD&to=YYYY-MM-DD`.  
  **Response**: 200 OK con lista di items JSON `{id,title, due_date, status, area}`.  
- **PUT /update_item** – Aggiorna un item esistente.  
  **Request JSON**: `{ "item_id": "...", "new_due_date?" , "new_status?" , "notes?" }`.  
  **Response**: 200 OK.  
- **GET /search_items** – Ricerca testuale negli item (fuzzy match).  
  **Query**: `?q=parole`.  
  **Response**: 200 OK, array di `{id,title,matched_field}`.  
- **POST /create_event** – Crea un evento calendario.  
  **Request JSON**: `{title, description?, start_time, end_time, reminder?}`.  
  **Response**: 201 Created con `{ "event_id": "..." }`.  
- **GET /list_events** – Elenca eventi (simile a list_items).  
- **POST /save_note** – Salva una nota libera.  
  **Request JSON**: `{ "title", "content" }`.  
  **Response**: 201 Created.  
- **GET /daily_briefing** – Genera il briefing quotidiano.  
  **Query**: `?date=YYYY-MM-DD`.  
  **Response**: 200 OK con testo o struttura delle attività del giorno.  

Ciascun endpoint restituisce codici HTTP standard (200 OK, 201 Created, 400 Bad Request, 404 Not Found, 500 Internal Error) e JSON come indicato. Ad esempio, il payload `capture_item` minimal potrebbe essere:

```json
POST /capture_item
{
  "title": "Controllare contratto affitto Borgo Panigale",
  "source_text": "controllare contratto affitto Borgo Panigale",
  "due_in_days": 14,
  "soft_deadline": true
}
```

La risposta tipica: 
```json
HTTP/1.1 201 Created
{ "task_id": "abcd1234", "status": "created" }
``` 

(Campi facoltativi come `description`, `due_date`, o `reminder` si usano solo se GPT li fornisce con alta confidenza).

## 2. Schema JSON delle Action 
Il GPT, in risposta a ciascun comando conversazionale, deve emettere **solo JSON strutturato** (da tornare all’API dietro), non testo libero. Di seguito gli esempi di payload per le azioni chiave:

- **create_task** (o `capture_item`):  
  ```json
  {
    "tool": "create_task",
    "arguments": {
      "title": "Chiamare HERA",
      "description": "Promemoria generato da input utente",
      "due_date": null,
      "due_in_days": 3,
      "reminder_days_before": 1,
      "soft_deadline": true,
      "confidence": 0.92,
      "source_text": "ricordami di chiamare HERA"
    }
  }
  ```
  Dove:
  - `title`: breve stringa.
  - `due_date`: data ISO (se nota).
  - `due_in_days`: integer (scadenza suggerita se no data precisa).
  - `reminder_days_before`: quanti giorni prima inviare allarme.
  - `soft_deadline`: se true, non scadenza fissa ma promemoria flessibile.
  - `confidence`: valore 0-1 su correttezza interpretazione (soglia, es. <0.7 = chiedere conferma).
  - `source_text`: frase utente originale.
- **update_task**:  
  ```json
  {
    "tool": "update_task",
    "arguments": {
      "task_id": "abcd1234",
      "new_due_date": "2026-03-20",
      "new_status": "NEEDS-ACTION",
      "notes": "Spostato come richiesto"
    }
  }
  ```
- **create_event**:  
  ```json
  {
    "tool": "create_event",
    "arguments": {
      "title": "Riunione progetto X",
      "start": "2026-03-10T10:00:00",
      "end": "2026-03-10T11:00:00",
      "description": "In ufficio con il team",
      "reminder_minutes": 60
    }
  }
  ```
- **save_note**:  
  ```json
  {
    "tool": "save_note",
    "arguments": {
      "title": "Nota Capitale Ovest",
      "content": "Ricordarsi dei documenti del notaio..."
    }
  }
  ```
- **daily_briefing**:  
  ```json
  {
    "tool": "daily_briefing",
    "arguments": {
      "date": "2026-03-09"
    }
  }
  ```
Nella progettazione delle action va rispettata la documentazione OpenAI: ogni tool ha uno *schema JSON* definito, come descritto nella guida di **Function Calling【8†L618-L627】【8†L642-L651】**. La chiave `tool` indica quale azione eseguire, e `arguments` contiene i campi richiesti dall’OpenAPI sopra.

## 3. Mapping verso Nextcloud  
Il **bridge** di integrazione traduce gli oggetti JSON in risorse Nextcloud:

- **CalDAV VTODO (Tasks)**:  
  Il campo `title` diventa **SUMMARY**, `description` ➔ **DESCRIPTION**. Se `due_date` è presente, si mappa in **DUE** (RFC 5545【5†L1-L4】). Se `due_in_days` è dato, il bridge calcola la data e la usa come DUE. Se `soft_deadline=true` e nessuna data fissa, si crea un VTODO con solo **DTSTART** pari a oggi (per salvarlo) e un **VALARM** (o NOTIFY interno) per `reminder_days_before`. Il **UID** e **DTSTAMP** sono generati univocamente (ad es. UUID). Example (VTODO ICS snippet):
  ```
  BEGIN:VCALENDAR
  VERSION:2.0
  BEGIN:VTODO
  UID:abcd1234
  DTSTAMP:20260309T070000Z
  SUMMARY:Chiamare HERA
  DESCRIPTION:Possibile codice cliente a portata di mano
  DUE:20260312T090000Z
  PRIORITY:5
  STATUS:NEEDS-ACTION
  END:VTODO
  END:VCALENDAR
  ```
  La priorità numerica (1-9) può derivare da un valore come `priority: high|medium|low` suggerito, tradotto in PRI 1/5/9.

- **CalDAV VEVENT (Calendar)**:  
  I campi `title`, `start`, `end`, `description` mappano in SUMMARY, DTSTART, DTEND, DESCRIPTION. Il reminder si traduce in un `VALARM` con OFFSET ante (anche JSON `reminder_minutes` trasformato in trigger MINUTES). Esempio ICS:
  ```
  BEGIN:VEVENT
  UID:evt1234
  DTSTAMP:20260309T080000Z
  DTSTART:20260310T100000Z
  DTEND:20260310T110000Z
  SUMMARY:Riunione progetto X
  DESCRIPTION:Con il team tecnico
  BEGIN:VALARM
  TRIGGER:-PT60M
  ACTION:DISPLAY
  DESCRIPTION:Promemoria: Riunione progetto X fra 1h.
  END:VALARM
  END:VEVENT
  ```
  Queste entità si salvano sotto `/remote.php/dav/calendars/{user}/{calendar}/...`.

- **WebDAV/Files (Note)**:  
  L’app Notes archivia i contenuti come file Markdown in una cartella `Notes`. Per semplicità, il bridge può usare la **API WebDAV** per creare un file Markdown. Ad es.: un POST a `/remote.php/dav/files/{user}/Notes/Titolo.md` con il campo `content`. In alternativa, si può usare la **Notes REST API** per creare note (usando OC-API e `ocs/v2.php/apps/notes/api/v1/notes`【13†L363-L372】【13†L373-L381】). L’autenticazione avviene con *app password* Nextcloud (OC-APIRequest header). Esempio curl:
  ```bash
  curl -u user:app_password -X PUT -H "Content-Type: text/plain" \
       --data "Contenuto della nota in markdown" \
       https://cloud.example.com/remote.php/dav/files/user/Notes/MiaNota.md
  ```

- **UID e conflitti**:  
  Ogni risorsa (task/evento) deve avere un UID univoco (preferibilmente UUID). In caso di aggiornamenti, il bridge usa l’UID per trovare l’item corrispondente e aggiornarlo. Se si tenta di creare due task con lo stesso titolo e simili date, usare la **deduplica** fuzzy: se testo e date sono prossimi, identificare match (ad es. simili sopra 80%) per evitare duplicati. In caso di conflitto DAV (HTTP 409), il sistema può cambiare l’UID o annullare la creazione. Le modifiche devono usare `If-Match` con ETag per evitare overwrite accidentali.
  
- **Sincronizzazione e conflitti**:  
  L’uso di CalDAV assegna controlli ETag e revisioni di iCalendar. Se due client modificano lo stesso VTODO, Nextcloud genera conflitti (`.conflict`) nel file system. Il bridge deve rilevare l’ETag prima dell’update e gestire il 412 Precondition Failed richiesto. Idealmente, mantenere l’ultima versione sul bridge e rifare la scrittura. Le sottoscrizioni CalDAV (client mobili) sincronizzano poi lo stato.

Le integrazioni con Nextcloud necessitano sempre di SSL (https), `OCS-APIRequest: true` per API JSON, e credenziali scelte con *least privilege*. I dettagli sono documentati in Nextcloud (capabilities, API app password【13†L363-L372】).

## 4. Regole decisionali e politiche 
Per rendere “intelligente” l’agente, definiamo come scegliere date e azioni:

- **Date rigide vs promemoria**:  
  - Se l’utente include una data esplicita (es. “il 16 giugno”, “entro domani”), usare come `due_date`.  
  - Se no data ma il task è tempo-sensibile (“revisione”, “pagamento”, “scadenza”), usare `due_in_days` con valori di default (es. 14 giorni per revisione annuale, 7 giorni per telefonata).  
  - **Soft deadline**: se incerto o su richiesta (“ricordami”), settare `soft_deadline=true` e generare solo un alarm. In CalDAV si può mettere DUE = oggi+soft_range e PRIORITY bassa.  
  - **Reminder**: di default un giorno prima per task con scadenza, o poche ore prima per eventi.
- **Confidence**: GPT fornisce un livello (0-1) di quanto è sicuro dell’interpretazione. Politica:
  - ≥0.8: crea subito il task con i campi dedotti.  
  - 0.5–0.8: crea un task in **Inbox** (da rivedere), segnalandolo nell’interfaccia.  
  - <0.5: chiedi conferma all’utente prima di creare.
- **Deduplicazione (fuzzy)**: prima di creare un nuovo item, il bridge fa `GET /search_items?q=frase` per verificare se esiste già un task simile. Se il titolo e scadenza sono molto simili (ad es. 80% di similarità, string distance o `Levenshtein`), non creare duplicato ma restituire l’`id` esistente. Ad esempio, “chiamare HERA 15/03” vs “ricordami HERA 15 marzo” sarebbe considerato medesimo.
- **Subtask**: il modello ICS CalDAV supporta solo VTODO base (no subtasks ufficiale). Si possono emulare usando percentuali di completamento o titoli con prefissi. Invece, potrebbe creare un’altra task con riferimento (“subtask of X”) o inserire una nota. Un approccio semplice: non implementare subtasks nativamente nell’MVP.
- **Attachments**: se l’utente menziona allegati (es. “allega contratto XYZ”), il bridge può creare un file su WebDAV e inserire il link nel DESCRIPTION del task (o come allegato Nextcloud, se configurato). Spesso è sufficiente dire “vedi file /contratti/XYZ.pdf”. Nell’MVP, evitare complicazioni e usare un link alla condivisione del file.
- **Priorità**: dedurre da parole chiave (“urgente”, “entro breve”) e mapparle a 1=high,5=normal,9=low. Le scadenze normative come tasse hanno priorità alta.
- **Politica “Ask User”**: il sistema deve porsi come una segretaria. Ad es., se GPT ha dubbi (“devo fare la revisione” senza dettaglio), può rispondere con un quesito breve (“Vuoi che la rischedulo entro fine mese?”). Questo avviene solo se `confidence` bassa o richiesta esplicita di chiarimenti. Però l’obiettivo è minimizzare le domande: preferire un default automatico (soft promemoria) se incerto, piuttosto che interrompere troppo la conversazione.

Queste regole decidono come trasformare ogni frase libera in un operazione efficace su Nextcloud.

## 5. Flussi conversazionali 
Descriviamo come l’utente interagisce e come GPT risponde:

- **Capture semplice**: l’utente scrive qualcosa come “ricordami di chiamare HERA”. Il prompt va al GPT Action `capture_item` che estrae titolo e suggerisce scadenza. Il GPT risponde (tramite tool call) con JSON `create_task` come visto sopra. Il bridge crea il task. GPT conferma in chat: “Ok, fatto. Ti ricorderò di chiamare HERA tra 3 giorni. Ti servirà il codice cliente.” 
- **Follow-up / domande**: se GPT non è sicuro (confidence bassa), può chiedere: “Quando devi fare la revisione?” o “Preferisci ricordartelo domani o settimana prossima?”. L’input utente definisce `due_date` e GPT ripete l’azione `update_task`.
- **Update/Reschedule**: es. “sposta revisione al 20 marzo”. GPT usa l’action `update_task` con `new_due_date=2026-03-20`. Il bridge aggiorna VTODO DUE a 20/03. GPT risponde “Task aggiornato: Revisione fissata al 20 marzo”.
- **Referenze contestuali**: usando la memoria temporanea della conversazione, GPT può rispondere a riferimenti come “quella cosa di HERA” collegandola allo stesso task creato. Se necessario, GPT farà una chiamata `list_items` o `search_items` per ottenere ID e titolo esatti. Esempio: Utente: “sposta al 18 marzo”. GPT: “Intendi la telefonata a HERA?” e poi aggiorna.
- **Daily briefing**: ogni mattina un job richiama `daily_briefing?date=OGGI`. Il backend aggrega task scaduti, in scadenza, eventi del giorno, e invia a GPT (`tool: daily_briefing`). GPT produce un testo tipo:
  ```
  Buongiorno! Oggi, 9 marzo 2026:
  - *Lavoro*: ore 10 riunione su progetto X; preparare il report.
  - *Immobili*: controllare contratto affitto Borgo Panigale.
  - *Personale*: prenotare revisione auto prima del 20.
  
  Da fare assolutamente:
  - inviare mail al notaio entro oggi.
  ```
  Questo briefing viene inviato all’utente via chat (o email/Telegram) come lista chiara e suddivisa.

- **Esempi conversazione**: 

  - Utente: *“devo prenotare il bimini”*  
    GPT (Action): `create_task` con titolo “Prenotare bimini”, `due_in_days=14`.  
    GPT (Chat): “Fatto, ho aggiunto 'Prenotare bimini' senza scadenza fissa; ti ricorderò più tardi.”

  - Utente: *“sposta la revisione al 25/03”*  
    GPT (Action): `update_task` con id trovato tramite `search_items`.  
    GPT (Chat): “Ok, la revisione dell’auto è stata rimandata al 25 marzo.”

  - Utente: *“che c’è da fare domani?”*  
    GPT (Action): `list_items?from=2026-03-10&to=2026-03-10` + `list_events`.  
    GPT (Chat): “Domani c’è: 10:00 riunione con X; controllare pagamento affitto se dovuto; appuntamento con ingegnere alle 16.”

Il **prompt template** per il briefing include l’elenco di attività scadute, imminenti e contestuali. Ad esempio:
```txt
Genera un briefing giornaliero per la data {{date}} basato sui seguenti task ed eventi:
TASK:
{{list_open_tasks}}
EVENT:
{{list_events_today}}
Output: lista puntata o paragrafi brevi.
```
Questo sfrutta le risposte JSON convertite in testo. 

## 6. Architettura proposta 
**Componenti**:
- **Front-end**: ChatGPT Custom GPT con Actions (o chat web/Telegram) come UI conversazionale.
- **Orchestrator Backend**: applicazione (Node.js/Python) che espone gli endpoint OpenAPI sopra e chiama OpenAI API. Recepisce risposte del modello e chiama le azioni.
- **Bridge Nextcloud**: parte dello stesso backend o micro-servizio, che effettua chiamate HTTP a Nextcloud (CalDAV, WebDAV, Notes API). Gestisce credenziali/app-password.
- **Scheduler**: job CRON (o libreria tipo APScheduler) nel backend per triggerare `/daily_briefing` ogni mattina e inviare output all’utente.

Di seguito il diagramma di alto livello (Mermaid):

```mermaid
graph TB
  subgraph Conversazione
    User -->|chat| GPT(Custom)
    GPT(Custom) -. Tool Call .-> Orchestrator
  end
  subgraph Backend
    Orchestrator -->|REST API calls| NextcloudBridge
    Scheduler -->|trigger daily_briefing| Orchestrator
  end
  subgraph Nextcloud
    NextcloudBridge -->|CalDAV/WebDAV/Notes| NextcloudServer
    NextcloudServer -->|storage tasks/events/notes| DataStorage
  end
```

**Hosting e costi**:
- **Nextcloud**: server già esistente (0€ se self-hosted). Se no, un VPS base (€5-10/mese).
- **Backend**: può andare su lo stesso server o altrove. Un piccolo VPS (2 vCPU, 512MB) costa ≈3-5€ mensili. 
- **OpenAI API**: costi minimi (sotto 10€ al mese per uso leggero).
- **Scheduler & dominio**: canone domini e hosting SSL già esistenti (transazionali trascurabili).

## 7. Sicurezza e Privacy 
- **Autenticazione**: Nextcloud con **app password** dedicata (non usare password dell’utente). Il bridge conserva l’app password in variabili d’ambiente cifrate.
- **Least Privilege**: l’app-password deve avere solo permessi su Calendar/Tasks/Files (Nextcloud non supporta permessi granulari tramite app-password, quindi garantire solo all’app in questione).
- **Logging**: tracciare le azioni (chi ha creato/modificato cosa e quando), per audit e debug. Salvare i log in un file sicuro e limitare accesso.
- **Crittografia**: tutte le comunicazioni via HTTPS (Nextcloud e OpenAI). Non memorizzare testo sensibile oltre il necessario (ad esempio, cancellare le conversazioni dopo uso).
- **Retention/GDPR**: i dati rimangono su Nextcloud (che è self-hosted), riducendo il rischio terze parti. Fare attenzione a informazioni personali presenti nelle conversazioni, gestirle come dati a lungo termine (il bridge può eliminare vecchie note non più utili). Assicurarsi che l’utente autorizzi la memorizzazione di task privati sulla piattaforma.
- **OpenAI privacy**: se si usa ChatGPT Actions, accettare le policy OpenAI su dove va l’input (prompt). Non inviare dati sensibili non necessari a OpenAI.

## 8. Test plan e rollout 
Suddividere lo sviluppo in MVP incrementali:

- **Fase 1 (Capture base)**:  
  - Endpoint: `capture_item`, `list_items`, `update_item`.  
  - Flusso: testare che frasi semplici creino/vengano recuperati i task.  
  - Input/Output es.: 
    - Input: *“ricordami di chiamare HERA”*  
    - Output (JSON e riscontro chat): `{tool: "create_task", args:{...}}` e chat “Task creato”.
  - Verifica: task appare nella app Tasks Nextcloud con giusti campi.
  - Test: payload curl all’API, verifica DB.

- **Fase 2 (Note ed eventi)**:  
  - Aggiunta `create_event`, `list_events`, `save_note`.  
  - Esempi: 
    ```bash
    curl -u user:pass -X POST -H "Content-Type:application/json" \
      -d '{"tool":"create_event","arguments":{"title":"Riunione","start":"2026-03-10T10:00","end":"2026-03-10T11:00","reminder_minutes":30}}' \
      https://api.tuodominio.local/call
    ```  
  - Verifica: evento visibile in Nextcloud Calendar; note come file .md.
  
- **Fase 3 (Briefing e refine)**:  
  - Endpoint `daily_briefing`, `search_items`.  
  - Implementare scheduler e prompt template.  
  - Simulare più giorni, verificare prompt output utente.  
  - Test flussi conversazionali reali con utenti.

**Checklist finale**:

| Endpoint        | Metodo | Campi Principali         | Output        |
|-----------------|--------|--------------------------|---------------|
| POST /capture_item | POST   | title, source_text, due_date/due_in_days, soft_deadline, confidence | `{task_id, status}` |
| GET /list_items   | GET    | from, to                 | `[{id,title,due,status},...]` |
| PUT /update_item  | PUT    | item_id, new_due_date, notes | `{updated: true}` |
| GET /search_items | GET    | q (string)              | `[{id,title}]` |
| POST /create_event | POST  | title,start,end,reminder | `{event_id}`  |
| GET /list_events  | GET    | from,to                 | `[{id,title,...}]` |
| POST /save_note   | POST   | title, content          | `{note_id}`   |
| GET /daily_briefing | GET | date                    | `{briefing_text}` |
  
Ogni endpoint deve restituire HTTP 200 o 201 con JSON, errori codificati (400,404,500). Nelle risposte del GPT (tool calls), i campi minimi sono quelli indicati (titolo, date, ecc.) e vanno convertiti come mostrato. Tutto il traffico deve usare SSL, autenticazione Basic+OCS-APIRequest su Nextcloud, e token di sessione protetta tra GPT e orchestrator.

In conclusione, questo design fornisce un **sistema “segretaria AI” completo**: l’utente parla normalmente, GPT-process tool genera JSON, il bridge Nextcloud effettua le modifiche, e un’intelligenza sullo sfondo mantiene aggiornata la lista delle cose da fare. L’uso di standard (CalDAV, WebDAV, OCS) assicura compatibilità e data-portabilità, mentre le regole e i prompt garantiscono comportamenti coerenti con un assistente reale.

