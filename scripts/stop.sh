#!/usr/bin/env bash
JARVIS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$JARVIS_DIR/logs"

echo "Stopping JARVIS..."

for pid_file in "$LOG_DIR"/*.pid; do
    [ -f "$pid_file" ] || continue
    pid=$(cat "$pid_file")
    if kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null
        echo "  Stopped PID $pid ($(basename $pid_file .pid))"
    fi
    rm -f "$pid_file"
done

echo "JARVIS offline."
