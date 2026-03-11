#!/bin/bash
# Setup Apache2 Dual VirtualHosts per Nextcloud + Moneypenny
# Usage: sudo bash apache-dual-setup.sh

set -e

echo "🔧 Configurando Apache2 con 2 VirtualHosts (SNI)..."
echo ""
echo "   ilz.duckdns.org              → Nextcloud AIO"
echo "   moneypenny-ilz.duckdns.org   → Moneypenny Backend"
echo ""

# 1. Abilita i moduli proxy necessari
echo "✓ Abilitando moduli Apache..."
sudo a2enmod proxy
sudo a2enmod proxy_http
sudo a2enmod headers
sudo a2enmod rewrite
sudo a2enmod ssl
sudo a2enmod socache_shmcb

# 2. Copia la configurazione
echo "✓ Installando configurazione VirtualHost..."
sudo cp apache-dual-vhost.conf /etc/apache2/sites-available/moneypenny-dual.conf

# 3. Disabilita il vecchio sito se esiste
echo "✓ Disabilitando siti precedenti..."
sudo a2dissite moneypenny.conf 2>/dev/null || true
sudo a2dissite 000-default.conf 2>/dev/null || true

# 4. Abilita il nuovo sito
echo "✓ Abilitando sito Dual..."
sudo a2ensite moneypenny-dual.conf

# 5. Test configurazione
echo "✓ Verificando sintassi Apache..."
sudo apache2ctl configtest

# 6. Se configtest passa, riavvia
if sudo apache2ctl configtest | grep -q "Syntax OK"; then
    echo "✓ Sintassi OK"
    echo "✓ Riavviando Apache..."
    sudo systemctl restart apache2
    echo "✅ Apache riavviato!"
else
    echo "❌ Errore di sintassi! Controlla il file."
    exit 1
fi

echo ""
echo "==========================================="
echo "✅ Setup completato!"
echo "==========================================="
echo ""
echo "Accesso ai servizi:"
echo "  ilz.duckdns.org              → Nextcloud"
echo "  moneypenny-ilz.duckdns.org   → Moneypenny Backend"
echo ""
echo "Per CustomGPT usa:"
echo "  Schema URL: https://moneypenny-ilz.duckdns.org/openapi.json"
echo "  API Key: moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t"
echo ""
echo "Certificati utilizzati:"
echo "  - /etc/letsencrypt/live/ilz.duckdns.org/fullchain.pem"
echo "  - /etc/letsencrypt/live/ilz.duckdns.org/privkey.pem"
echo ""
echo "IMPORTANTE:"
echo "  1. Se moneypenny-ilz.duckdns.org NON ha certificato, genera uno:"
echo "     sudo certbot certonly -d moneypenny-ilz.duckdns.org"
echo ""
echo "  2. Aggiorna apache-dual-vhost.conf con il nuovo certificato"
echo ""
echo "Log:"
echo "  sudo tail -f /var/log/apache2/moneypenny-error.log"
echo "  sudo tail -f /var/log/apache2/nextcloud-error.log"
