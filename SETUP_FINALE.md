# 🚀 Moneypenny - Setup Finale per OpenAI CustomGPT

## 📊 Architettura

```
OpenAI CustomGPT
    ↓ (https://ilz.duckdns.org:8000/openapi.json)
    ↓
Apache Reverse Proxy (porta 8000, HTTPS)
    ↓ (http://localhost:7999)
    ↓
FastAPI Backend (porta 7999, HTTP interno)
    ↓
Nextcloud AIO (https://ilz.duckdns.org/)
```

## ✅ Checklist Setup

### 1. Configura Backend sulla porta 7999

```bash
cd /home/htpc/Progetti/Moneypenny

# Verifica che .env ha PORT=7999
grep "PORT=" .env

# Risultato atteso: PORT=7999
```

### 2. Installa e configura Apache2

```bash
# Rendi eseguibile lo script
chmod +x apache-setup.sh

# Esegui setup (richiede sudo)
sudo bash apache-setup.sh
```

Lo script farà:
- ✅ Abilita moduli proxy (proxy, proxy_http, headers, rewrite, ssl)
- ✅ Copia configurazione VirtualHost
- ✅ Testa sintassi Apache
- ✅ Riavvia Apache

### 3. Avvia Backend

```bash
# Rendi eseguibile
chmod +x run-backend.sh

# Avvia backend (in primo piano)
./run-backend.sh

# Oppure in background
nohup ./run-backend.sh > backend.log 2>&1 &
ps aux | grep uvicorn  # Verifica che è running
```

## 🧪 Test: Verifica che Tutto Funziona

### Test 1: Backend interno (porta 7999)
```bash
curl -s http://localhost:7999/health | jq .
# Risultato atteso: {"status":"healthy","service":"Moneypenny Backend","version":"0.1.0"}
```

### Test 2: Apache proxy HTTPS (porta 8000)
```bash
# HTTPS - Metti -k per ignorare certificato auto-firmato
curl -s -k https://localhost:8000/health | jq .

# Con API Key
curl -s -k -H "X-API-Key: moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t" \
  https://localhost:8000/api/v1/notes/list | jq . | head -20
```

### Test 3: OpenAPI Schema (per CustomGPT)
```bash
# Scarica lo schema
curl -s -k https://ilz.duckdns.org:8000/openapi.json | jq . | head -30

# Valida con Swagger
# Vai a: https://editor.swagger.io/
# Incolla l'URL o lo schema
```

### Test 4: Named URL (da esterno)
```bash
# Se sei fuori dalla rete locale
curl -s -k https://ilz.duckdns.org:8000/health | jq .
```

## 🔗 Configura OpenAI CustomGPT

1. Vai a: https://chatgpt.com/gpts/editor
2. Apri "Moneypenny" (o crea nuovo GPT)
3. Clicca "**Configure**" in alto
4. Vai a "**Custom actions**" → "**Create new action**"

### Importa Schema
- **Method**: GET
- **Schema Source**: URL
- **URL**: `https://ilz.duckdns.org:8000/openapi.json`
- Clicca "Import"

### Configura Autenticazione
1. **Authentication**: "API Key"
2. **API Key Placement**: "Header"
3. **Header Name**: `X-API-Key`
4. **API Key**: `moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t`
5. Clicca "**Save**"

### Attendi e Testa
- Aspetta 30 secondi che OpenAI scarichi lo schema
- Testa nel GPT: "Dammi la lista delle mie note"
- OpenAI dovrebbe rispondere!

## 📝 Log e Debugging

### Backend logs
```bash
# Se avviato in primo piano: Vedrai i log nel terminale
# Se avviato in background:
tail -f backend.log
```

### Apache logs
```bash
# Error log
sudo tail -f /var/log/apache2/moneypenny-error.log

# Access log
sudo tail -f /var/log/apache2/moneypenny-access.log
```

### Verifica Apache status
```bash
sudo apache2ctl status
sudo apache2ctl configtest

# Riavvia se necessario
sudo systemctl restart apache2
```

## 🔒 Security Checklist

- ✅ API Key impostata in `.env`
- ✅ SECURITY_ENABLED=true
- ✅ Certificati SSL Let's Encrypt configurati
- ✅ HTTPS su porta 8000
- ✅ Backend interno non esposto (porta 7999)

## 🐛 Troubleshooting

### "Cannot connect to https://ilz.duckdns.org:8000"
```bash
# Verifica che Apache ascolta su 8000
sudo netstat -tlnp | grep 8000
sudo ss -tlnp | grep 8000

# Verifica che backend ascolta su 7999
ss -tlnp | grep 7999

# Ricontrollare Apache config
sudo apache2ctl configtest
```

### "API not responding"
```bash
# Backend acceso?
curl http://localhost:7999/health

# Apache fa reverse proxy?
curl -v https://localhost:8000/health

# Log error
sudo tail -50 /var/log/apache2/moneypenny-error.log
```

### "SSL Certificate Error"
```bash
# Se usi certificato auto-firmato, aggiungi -k a curl
curl -k https://ilz.duckdns.org:8000/health

# Per OpenAI: Usa solo certificati validi (Let's Encrypt)
```

## 📞 Porte Finali

| Servizio | Porta | Protocollo | Accesso |
|----------|-------|-----------|---------|
| Backend | 7999 | HTTP | Locale |
| Apache Proxy | 8000 | HTTPS | Pubblico |
| OpenAPI Schema | 8000 | HTTPS | CustomGPT |

## 🎯 Prossimi Passi

1. ✅ Backend su 7999
2. ✅ Apache proxy su 8000
3. ✅ CustomGPT connesso
4. 📍 **TU SEI QUI**
5. 🎉 Usa Moneypenny nel GPT!

---

**Fatto? Prova il GPT!** 

Chiedi a Moneypenny: *"Aggiungi una nota su test setup"* 🚀
