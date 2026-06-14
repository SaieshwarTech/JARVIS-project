#!/bin/bash
# Start JARVIS WhatsApp Gateway

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WA_DIR="$(dirname "$SCRIPT_DIR")"
PID_FILE="$WA_DIR/whatsapp.pid"
LOG_DIR="$HOME/Desktop/JARVIS/logs"

mkdir -p "$LOG_DIR"

# Check if already running
if [ -f "$PID_FILE" ]; then
  PID=$(cat "$PID_FILE")
  if kill -0 "$PID" 2>/dev/null; then
    echo "JARVIS WhatsApp is already running (PID: $PID)"
    exit 0
  fi
fi

echo "Starting JARVIS WhatsApp Gateway..."
cd "$WA_DIR"

nohup node index.js >> "$LOG_DIR/whatsapp.log" 2>&1 &
PID=$!
echo $PID > "$PID_FILE"

sleep 2
if kill -0 "$PID" 2>/dev/null; then
  echo "✅ JARVIS WhatsApp started (PID: $PID)"
  echo "   Logs: tail -f $LOG_DIR/whatsapp.log"
  echo "   QR code will appear in logs on first run"
else
  echo "❌ Failed to start. Check logs: $LOG_DIR/whatsapp.log"
  rm -f "$PID_FILE"
  exit 1
fi
