"""JARVIS Speaker — edge-tts (Microsoft Neural Voice) with espeak-ng fallback"""
from __future__ import annotations
import asyncio
import logging
import os
import queue
import re
import subprocess
import tempfile
import threading
from pathlib import Path

logger = logging.getLogger("jarvis.voice.speaker")

VOICE = "en-US-GuyNeural"   # Deep, professional male voice — closest to movie JARVIS
RATE  = "+5%"                # Slightly faster than default
PITCH = "-5Hz"               # Slightly deeper


def _clean(text: str) -> str:
    """Strip markdown before speaking."""
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`]+`", lambda m: m.group().strip("`"), text)
    text = re.sub(r"[*_~#>|]", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    # Trim very long responses for voice
    if len(text) > 500:
        text = text[:497] + "..."
    return text


class Speaker:
    def __init__(self, config: dict | None = None) -> None:
        self.config = config or {}
        self._q: queue.Queue[str | None] = queue.Queue()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="jarvis-speaker")
        self._thread.start()
        self._muted = False

    # ── Public API ────────────────────────────────────────────────────

    def say(self, text: str) -> None:
        if self._muted:
            return
        cleaned = _clean(text)
        if cleaned:
            self._q.put(cleaned)

    def interrupt_and_say(self, text: str) -> None:
        """Clear queue and speak immediately."""
        while not self._q.empty():
            try:
                self._q.get_nowait()
            except queue.Empty:
                break
        self.say(text)

    def notify(self, title: str, body: str) -> None:
        try:
            subprocess.Popen(
                ["notify-send", "-t", "4000", title, body],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except FileNotFoundError:
            pass

    def mute(self) -> None:
        self._muted = True

    def unmute(self) -> None:
        self._muted = False

    def stop(self) -> None:
        self._q.put(None)

    # ── Internal ──────────────────────────────────────────────────────

    def _loop(self) -> None:
        while True:
            item = self._q.get()
            if item is None:
                break
            self._speak(item)

    def _speak(self, text: str) -> None:
        if self._try_edge_tts(text):
            return
        self._try_espeak(text)

    def _try_edge_tts(self, text: str) -> bool:
        try:
            import edge_tts

            async def _gen():
                tts = edge_tts.Communicate(text, voice=VOICE, rate=RATE, pitch=PITCH)
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                    fname = f.name
                await tts.save(fname)
                return fname

            loop = asyncio.new_event_loop()
            try:
                fname = loop.run_until_complete(_gen())
            finally:
                loop.close()

            subprocess.run(
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", fname],
                timeout=60
            )
            os.unlink(fname)
            return True
        except Exception as exc:
            logger.warning("edge-tts failed: %s", exc)
            return False

    def _try_espeak(self, text: str) -> None:
        try:
            subprocess.run(
                ["espeak-ng", "-s", "155", "-p", "30", "-a", "180", text],
                timeout=30, capture_output=True
            )
        except Exception as exc:
            logger.error("espeak-ng failed: %s", exc)
