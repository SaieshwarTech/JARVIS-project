#!/bin/bash
# Restart JARVIS WhatsApp Gateway

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "Restarting JARVIS WhatsApp..."
bash "$SCRIPT_DIR/stop-whatsapp.sh"
sleep 2
bash "$SCRIPT_DIR/start-whatsapp.sh"
