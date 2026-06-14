"""JARVIS Wake Word Engine — "Hey Jarvis" detection using Whisper"""
from __future__ import annotations
import logging
import queue
import threading
import time
import struct
from typing import Callable

logger = logging.getLogger("jarvis.voice.wakeword")

WAKE_PHRASES = ["hey jarvis", "jarvis", "hey j.a.r.v.i.s", "ok jarvis"]
SAMPLE_RATE = 16000
CHUNK = 1024
SILENCE_THRESHOLD = 500
SILENCE_CHUNKS = 20


class WakeWordEngine:
    def __init__(self, config: dict | None = None) -> None:
        self.config = config or {}
        self.wake_phrases = WAKE_PHRASES
        self._running = False
        self._listening_for_command = False
        self._audio_buffer: list[bytes] = []
        self._silence_count = 0
        self._on_wake: list[Callable] = []
        self._on_command: list[Callable[[str], None]] = []
        self._model = None
        self._pa = None
        self._stream = None

    def on_wake(self, cb: Callable) -> None:
        self._on_wake.append(cb)

    def on_command(self, cb: Callable[[str], None]) -> None:
        self._on_command.append(cb)

    def _load_whisper(self) -> bool:
        try:
            import whisper
            model_size = self.config.get("stt_model", "base")
            logger.info("Loading Whisper model: %s", model_size)
            self._model = whisper.load_model(model_size)
            logger.info("Whisper ready")
            return True
        except Exception as exc:
            logger.error("Whisper load failed: %s", exc)
            return False

    def _is_loud_enough(self, audio_chunk: bytes) -> bool:
        shorts = struct.unpack(f"{len(audio_chunk)//2}h", audio_chunk)
        rms = (sum(s**2 for s in shorts) / len(shorts)) ** 0.5
        return rms > SILENCE_THRESHOLD

    def _transcribe(self, audio_data: bytes) -> str:
        if not self._model:
            return ""
        try:
            import numpy as np
            import io, wave, tempfile, os
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                wav_path = f.name
            with wave.open(wav_path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(audio_data)
            result = self._model.transcribe(wav_path, language="en", fp16=False)
            os.unlink(wav_path)
            return result["text"].lower().strip()
        except Exception as exc:
            logger.debug("Transcription error: %s", exc)
            return ""

    def _is_wake_word(self, text: str) -> bool:
        return any(phrase in text for phrase in self.wake_phrases)

    def _emit_wake(self) -> None:
        logger.info("Wake word detected!")
        for cb in self._on_wake:
            try:
                cb()
            except Exception:
                pass

    def _emit_command(self, text: str) -> None:
        logger.info("Command: %s", text)
        for cb in self._on_command:
            try:
                cb(text)
            except Exception:
                pass

    def start(self) -> None:
        if self._running:
            return
        if not self._load_whisper():
            logger.error("Cannot start wake word engine — Whisper unavailable")
            return
        self._running = True
        t = threading.Thread(target=self._run, daemon=True)
        t.start()
        logger.info("Wake word engine started. Say 'Hey Jarvis'...")

    def stop(self) -> None:
        self._running = False
        if self._stream:
            try:
                self._stream.stop_stream()
                self._stream.close()
            except Exception:
                pass
        if self._pa:
            try:
                self._pa.terminate()
            except Exception:
                pass

    def _run(self) -> None:
        try:
            import pyaudio
            self._pa = pyaudio.PyAudio()
            self._stream = self._pa.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=SAMPLE_RATE,
                input=True,
                frames_per_buffer=CHUNK,
            )
            logger.info("Microphone open. Listening...")

            collecting = False
            buffer: list[bytes] = []
            silence_after_speech = 0

            while self._running:
                try:
                    data = self._stream.read(CHUNK, exception_on_overflow=False)
                except Exception:
                    time.sleep(0.01)
                    continue

                loud = self._is_loud_enough(data)

                if loud:
                    collecting = True
                    silence_after_speech = 0
                    buffer.append(data)
                elif collecting:
                    buffer.append(data)
                    silence_after_speech += 1
                    if silence_after_speech >= SILENCE_CHUNKS:
                        # Process collected audio
                        audio_data = b"".join(buffer)
                        buffer = []
                        collecting = False
                        silence_after_speech = 0

                        if len(audio_data) > SAMPLE_RATE:  # at least 0.5s
                            t = threading.Thread(
                                target=self._process_audio,
                                args=(audio_data,),
                                daemon=True,
                            )
                            t.start()

        except ImportError:
            logger.error("PyAudio not installed — microphone unavailable")
        except Exception as exc:
            logger.exception("Wake word engine error: %s", exc)

    def _process_audio(self, audio_data: bytes) -> None:
        text = self._transcribe(audio_data)
        if not text:
            return

        if self._is_wake_word(text):
            self._emit_wake()
            # Extract command after wake word
            remainder = text
            for phrase in self.wake_phrases:
                remainder = remainder.replace(phrase, "").strip()
            if len(remainder) > 3:
                self._emit_command(remainder)
            else:
                # Wait for follow-up command
                self._listening_for_command = True
        elif self._listening_for_command:
            self._listening_for_command = False
            self._emit_command(text)
