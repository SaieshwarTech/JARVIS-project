#!/usr/bin/env bash
# JARVIS Start Script — all phases
set -e
JARVIS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$JARVIS_DIR/.venv/bin/activate"
LOG_DIR="$JARVIS_DIR/logs"
mkdir -p "$LOG_DIR"

CYAN='\033[0;36m'; GREEN='\033[0;32m'; BOLD='\033[1m'; NC='\033[0m'

echo -e "${BOLD}${CYAN}"
echo "  ⬡ JARVIS — Starting up..."
echo -e "${NC}"

# 1. Ollama
if ! pgrep -x "ollama" > /dev/null; then
    echo -e "  → Starting Ollama..."
    nohup ollama serve > "$LOG_DIR/ollama.log" 2>&1 &
    sleep 3
fi
echo -e "  ${GREEN}✓${NC} Ollama running (model: jarvis)"

# 2. Activate venv
if [ ! -f "$VENV" ]; then
    echo "  ✗ Virtual environment not found. Run: bash scripts/setup.sh"
    exit 1
fi
source "$VENV"
echo -e "  ${GREEN}✓${NC} Python environment activated"

# 3. API backend
fuser -k 8765/tcp > /dev/null 2>&1 || true
sleep 1
nohup python3 "$JARVIS_DIR/api/main.py" > "$LOG_DIR/api.log" 2>&1 &
echo $! > "$LOG_DIR/api.pid"
sleep 3
if curl -sf http://localhost:8765/ > /dev/null; then
    echo -e "  ${GREEN}✓${NC} JARVIS API online at http://localhost:8765"
else
    echo "  ⚠ API may still be starting..."
fi

# 4. Desktop UI
echo -e "  → Launching JARVIS desktop..."
nohup python3 "$JARVIS_DIR/desktop_app/main.py" > "$LOG_DIR/desktop.log" 2>&1 &
echo $! > "$LOG_DIR/desktop.pid"

# 5. WhatsApp Gateway (optional)
WA_DIR="$JARVIS_DIR/integrations/whatsapp"
if [ -d "$WA_DIR/node_modules" ]; then
    if ! pgrep -f "whatsapp/index.js" > /dev/null; then
        nohup node "$WA_DIR/index.js" >> "$LOG_DIR/whatsapp.log" 2>&1 &
        echo $! > "$WA_DIR/whatsapp.pid"
        echo -e "  ${GREEN}✓${NC} WhatsApp gateway started (check logs for QR if first run)"
    else
        echo -e "  ${GREEN}✓${NC} WhatsApp gateway already running"
    fi
else
    echo -e "  ⚠ WhatsApp not installed — run: cd $WA_DIR && npm install"
fi

echo ""
echo -e "${GREEN}${BOLD}  ⬡ JARVIS is online. Serving Sai.${NC}"
echo -e "  API:        ${CYAN}http://localhost:8765${NC}"
echo -e "  Docs:       ${CYAN}http://localhost:8765/docs${NC}"
echo -e "  Wake word:  ${CYAN}'Hey Jarvis'${NC}"
echo -e "  WhatsApp:   ${CYAN}tail -f $LOG_DIR/whatsapp.log${NC}"
echo -e "  Logs:       ${CYAN}$LOG_DIR/${NC}"
echo ""
