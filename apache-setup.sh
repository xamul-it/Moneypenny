#!/bin/bash
# Setup Apache2 Reverse Proxy per Moneypenny Backend
# Uso: sudo bash apache-setup.sh

set -e

echo "🔧 Configurando Apache2 per Moneypenny Backend..."

# 1. Abilita i moduli proxy necessari
echo "✓ Abilitando moduli Apache..."
sudo a2enmod proxy
sudo a2enmod proxy_http
sudo a2enmod headers
sudo a2enmod rewrite
sudo a2enmod ssl

# 2. Copia la configurazione
echo "✓ Installando configurazione VirtualHost..."
sudo cp apache-moneypenny.conf /etc/apache2/sites-available/moneypenny.conf

# 3. Abilita il sito
echo "✓ Abilitando sito Moneypenny..."
sudo a2ensite moneypenny.conf

# 4. Disabilita default se necessario (opzionale)
# sudo a2dissite 000-default.conf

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
echo "Configurazione:"
echo "  • Backend interno: http://localhost:7999"
echo "  • Esposto pubblico: https://ilz.duckdns.org:8000"
echo ""
echo "Per CustomGPT Actions usa:"
echo "  Schema URL: https://ilz.duckdns.org:8000/openapi.json"
echo "  API Key Header: X-API-Key"
echo "  API Key Value: moneypenny-sk-7a9f3b2c4d8e1f5g6h9k0m2n3p5q7r9t"
echo ""
echo "Testa:"
echo "  curl https://ilz.duckdns.org:8000/health"
echo "  curl -k https://ilz.duckdns.org:8000/openapi.json | jq . | head -20"
echo ""
echo "Certificati SSL configurati:"
echo "  - /etc/letsencrypt/live/ilz.duckdns.org/fullchain.pem"
echo "  - /etc/letsencrypt/live/ilz.duckdns.org/privkey.pem"
echo ""
echo "Log:"
echo "  sudo tail -f /var/log/apache2/moneypenny-error.log"
echo "  sudo tail -f /var/log/apache2/moneypenny-access.log"
