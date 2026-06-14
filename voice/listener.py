"""JARVIS Voice Listener — wake word detection + continuous listening"""
from __future__ import annotations
import asyncio
import logging
import threading
import queue
from typing import Callable

logger = logging.getLogger("jarvis.voice.listener")

WAKE_WORD = "hey jarvis"
CHUNK_DURATION = 3.0  # seconds per audio chunk


class VoiceListener:
    def __init__(self, config: dict | None = None) -> None:
        self.config = config or {}
        self.wake_word = self.config.get("wake_word", WAKE_WORD).lower()
        self._running = False
        self._audio_queue: queue.Queue = queue.Queue()
        self._callbacks: list[Callable[[str], None]] = []
        self._wake_detected_callbacks: list[Callable[[], None]] = []

    def on_command(self, callback: Callable[[str], None]) -> None:
        self._callbacks.append(callback)

    def on_wake(self, callback: Callable[[], None]) -> None:
        self._wake_detected_callbacks.append(callback)

    def _emit_command(self, text: str) -> None:
        for cb in self._callbacks:
            try:
                cb(text)
            except Exception as exc:
                logger.error("Command callback error: %s", exc)

    def _emit_wake(self) -> None:
        for cb in self._wake_detected_callbacks:
            try:
                cb()
            except Exception as exc:
                logger.error("Wake callback error: %s", exc)

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        thread = threading.Thread(target=self._listen_loop, daemon=True)
        thread.start()
        logger.info("Voice listener started. Wake word: '%s'", self.wake_word)

    def stop(self) -> None:
        self._running = False
        logger.info("Voice listener stopped")

    def _listen_loop(self) -> None:
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            recognizer.energy_threshold = 300
            recognizer.dynamic_energy_threshold = True
            recognizer.pause_threshold = 0.8

            with sr.Microphone() as source:
                logger.info("Calibrating microphone...")
                recognizer.adjust_for_ambient_noise(source, duration=1)
                logger.info("Microphone ready. Listening for '%s'...", self.wake_word)

                waiting_for_command = False

                while self._running:
                    try:
                        audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
                        text = recognizer.recognize_whisper(audio, model="base", language="english")
                        text = text.lower().strip()

                        if not text:
                            continue

                        logger.debug("Heard: %s", text)

                        if self.wake_word in text:
                            logger.info("Wake word detected!")
                            self._emit_wake()
                            waiting_for_command = True
                            remainder = text.replace(self.wake_word, "").strip()
                            if len(remainder) > 3:
                                logger.info("Inline command: %s", remainder)
                                self._emit_command(remainder)
                                waiting_for_command = False
                        elif waiting_for_command:
                            logger.info("Command: %s", text)
                            self._emit_command(text)
                            waiting_for_command = False

                    except Exception:
                        pass

        except ImportError:
            logger.error("speech_recognition not installed — voice disabled")
        except Exception as exc:
            logger.exception("Listener error: %s", exc)
