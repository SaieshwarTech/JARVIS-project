#!/usr/bin/env bash
JARVIS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$JARVIS_DIR/.venv/bin/activate"

echo "Updating JARVIS..."

bash "$JARVIS_DIR/scripts/stop.sh"

source "$VENV"
pip install -r "$JARVIS_DIR/requirements.txt" --upgrade -q
echo "  ✓ Python packages updated"

ollama pull qwen2.5:3b 2>/dev/null || true
ollama pull qwen2.5-coder:3b 2>/dev/null || true
echo "  ✓ AI models updated"

echo "Update complete. Run start.sh to restart JARVIS."
