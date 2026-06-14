#!/usr/bin/env bash
# JARVIS Full Setup — Phases 1-5
set -e
JARVIS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$JARVIS_DIR/.venv"
LOG="$JARVIS_DIR/logs/setup.log"
mkdir -p "$JARVIS_DIR/logs" "$JARVIS_DIR/data"

RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'
ok()  { echo -e "  ${GREEN}✓${NC} $1"; }
log() { echo -e "  ${CYAN}→${NC} $1"; }
err() { echo -e "  ${RED}✗${NC} $1"; }

clear
echo -e "${BOLD}${CYAN}"
cat << 'LOGO'
     ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
     ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
     ██║███████║██████╔╝╚██╗ ██╔╝██║███████╗
██   ██║██╔══██║██╔══██╗ ╚████╔╝ ██║╚════██║
╚█████╔╝██║  ██║██║  ██║  ╚══╝   ██║███████║
 ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝         ╚═╝╚══════╝
LOGO
echo -e "${NC}  Full Setup — Phases 1-5${NC}"
echo ""

# System packages
log "Installing system packages..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3-pip python3-venv python3-dev \
    espeak-ng libespeak-ng1 \
    portaudio19-dev \
    tesseract-ocr tesseract-ocr-eng \
    ffmpeg libsm6 libxext6 \
    libgl1-mesa-glx \
    aplay alsa-utils \
    xdotool xsel \
    libnotify-bin \
    2>/dev/null || true
ok "System packages installed"

# Python venv
log "Creating Python environment..."
python3 -m venv "$VENV"
source "$VENV/bin/activate"
pip install --upgrade pip setuptools wheel -q
ok "Virtual environment ready"

# Core packages
log "Installing Python packages..."
pip install -q \
    fastapi uvicorn httpx pydantic pyyaml psutil \
    PyQt6 \
    chromadb \
    Pillow mss \
    SpeechRecognition \
    schedule \
    openai-whisper \
    pytesseract \
    playwright \
    2>/dev/null || true
ok "Python packages installed"

# Ollama
log "Checking Ollama..."
if ! command -v ollama &>/dev/null; then
    curl -fsSL https://ollama.ai/install.sh | sh
fi
ok "Ollama: $(ollama --version)"

# Ensure models
log "Checking AI models..."
ollama pull qwen2.5-coder:7b 2>/dev/null &

# Build JARVIS model
if ! ollama list | grep -q "^jarvis"; then
    log "Building custom JARVIS model..."
    ollama create jarvis -f "$JARVIS_DIR/config/Modelfile" 2>/dev/null
fi
wait
ok "Models ready"

# Piper TTS
PIPER_DIR="$HOME/.local/share/piper"
mkdir -p "$PIPER_DIR"
log "Setting up Piper TTS..."
if ! command -v piper &>/dev/null; then
    PURL="https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_linux_x86_64.tar.gz"
    wget -q "$PURL" -O /tmp/piper.tar.gz
    tar -xzf /tmp/piper.tar.gz -C /tmp
    sudo cp /tmp/piper/piper /usr/local/bin/ 2>/dev/null || cp /tmp/piper/piper "$HOME/.local/bin/"
    rm -rf /tmp/piper /tmp/piper.tar.gz
    ok "Piper installed"
fi
VOICE="$PIPER_DIR/en_US-lessac-medium.onnx"
if [ ! -f "$VOICE" ]; then
    log "Downloading voice model..."
    BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium"
    wget -q "$BASE/en_US-lessac-medium.onnx" -O "$VOICE" || true
    wget -q "$BASE/en_US-lessac-medium.onnx.json" -O "${VOICE}.json" || true
fi
ok "Voice ready"

# Init database + index vault
log "Initializing memory and indexing Brain vault..."
source "$VENV/bin/activate"
python3 - << 'PYEOF'
import sys; sys.path.insert(0, '$JARVIS_DIR')
from memory.memory_manager import MemoryManager
from datetime import datetime
m = MemoryManager({
    'db_path': '/home/saieshwar/Desktop/JARVIS/data/jarvis.db',
    'chroma_path': '/home/saieshwar/Desktop/JARVIS/data/chroma',
    'vault_path': '/home/saieshwar/Documents/Brain/sai-brain',
    'vector_search_enabled': True,
})
m.store_fact('owner', 'Sai', 'system')
m.store_fact('version', 'JARVIS 1.0.0', 'system')
m.store_fact('setup_date', datetime.now().isoformat(), 'system')
print('Memory initialized')
result = m.index_vault()
print(f"Vault indexed: {result}")
PYEOF
ok "Memory and vault ready"

# Autostart
mkdir -p "$HOME/.config/autostart"
cat > "$HOME/.config/autostart/jarvis.desktop" << DESKTOP
[Desktop Entry]
Type=Application
Name=JARVIS
Comment=Personal AI Operating System
Exec=bash $JARVIS_DIR/scripts/start.sh
Terminal=false
Hidden=false
X-GNOME-Autostart-enabled=true
DESKTOP
ok "Autostart configured (starts on login)"

echo ""
echo -e "${GREEN}${BOLD}  ╔═══════════════════════════════╗${NC}"
echo -e "${GREEN}${BOLD}  ║  JARVIS Setup Complete! ✓     ║${NC}"
echo -e "${GREEN}${BOLD}  ╚═══════════════════════════════╝${NC}"
echo ""
echo -e "  Run: ${CYAN}bash $JARVIS_DIR/scripts/start.sh${NC}"
echo ""
