#!/bin/bash
# Stop JARVIS WhatsApp Gateway

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WA_DIR="$(dirname "$SCRIPT_DIR")"
PID_FILE="$WA_DIR/whatsapp.pid"

if [ ! -f "$PID_FILE" ]; then
  echo "No PID file found. Trying by process name..."
  pkill -f "node.*whatsapp/index.js" && echo "✅ Stopped" || echo "Not running"
  exit 0
fi

PID=$(cat "$PID_FILE")
if kill -0 "$PID" 2>/dev/null; then
  kill "$PID"
  sleep 1
  if kill -0 "$PID" 2>/dev/null; then
    kill -9 "$PID"
  fi
  echo "✅ JARVIS WhatsApp stopped (PID: $PID)"
else
  echo "Process $PID not running"
fi
rm -f "$PID_FILE"
