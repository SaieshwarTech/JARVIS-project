"""JARVIS — Main Orchestrator with voice, vault, and all agents"""
from __future__ import annotations
import asyncio
import logging
import sys
from pathlib import Path
from typing import Callable, AsyncGenerator

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from core.brain import JarvisBrain
from core.router import route, Intent
from memory.memory_manager import MemoryManager
from system_control.monitor import SystemMonitor

logger = logging.getLogger("jarvis.core")


class JARVIS:
    def __init__(self, config: dict | None = None) -> None:
        self.config = config or {}
        self.owner = "Sai"
        self._running = False
        self._on_response: list[Callable[[str, str], None]] = []

        logger.info("Initializing JARVIS...")
        self.brain = JarvisBrain(self.config.get("ai", {}))
        self.memory = MemoryManager(self.config.get("memory", {}))
        self.monitor = SystemMonitor()
        self.monitor.start_background()

        self._speaker = None
        self._voice_engine = None
        self._voice_enabled = False

        logger.info("JARVIS ready. Serving %s.", self.owner)

    @property
    def speaker(self):
        return self._speaker

    def on_response(self, callback: Callable[[str, str], None]) -> None:
        self._on_response.append(callback)

    def _emit(self, role: str, content: str) -> None:
        for cb in self._on_response:
            try:
                cb(role, content)
            except Exception as exc:
                logger.error("Callback error: %s", exc)

    def enable_voice(self) -> None:
        try:
            from voice.speaker import Speaker
            from voice.wake_word import WakeWordEngine

            self._speaker = Speaker(self.config.get("voice", {}))
            self._voice_engine = WakeWordEngine(self.config.get("voice", {}))

            self._voice_engine.on_wake(self._on_wake_word)
            self._voice_engine.on_command(self._on_voice_command)
            self._voice_engine.start()
            self._voice_enabled = True

            logger.info("Voice enabled. Wake word: 'Hey Jarvis'")
        except Exception as exc:
            logger.error("Voice init failed: %s", exc)

    def _on_wake_word(self) -> None:
        self._emit("system", "wake_word_detected")
        if self._speaker:
            self._speaker.interrupt_and_say("Yes Sai?")
        self._notify("JARVIS", "Listening...", "low")

    def _on_voice_command(self, text: str) -> None:
        logger.info("Voice command: %s", text)
        self._emit("user_voice", text)
        loop = asyncio.new_event_loop()
        response = loop.run_until_complete(self.process(text))
        loop.close()
        if self._speaker and response:
            self._speaker.say(response)

    def _notify(self, title: str, body: str, urgency: str = "normal") -> None:
        try:
            import subprocess
            subprocess.Popen(
                ["notify-send", "-u", urgency, "-t", "3000", "-a", "JARVIS", title, body],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    async def process(self, user_input: str, use_vault: bool = True) -> str:
        user_input = user_input.strip()
        if not user_input:
            return ""

        self.memory.add_message("user", user_input)
        self._emit("user", user_input)

        parsed = route(user_input)

        # Add system stats for system-related queries
        extra_ctx = ""
        if parsed.intent == Intent.SYSTEM:
            stats = self.monitor.get_stats()
            extra_ctx = (f"\n[System: CPU {stats['cpu']}%, RAM {stats['ram']}%, "
                         f"Disk {stats['disk']}%, Battery {stats.get('battery', {}).get('percent', 'N/A')}%]")

        # Vault search for non-trivial queries
        vault_ctx = ""
        if use_vault and len(user_input) > 10:
            context, vault_ctx = self.memory.get_context_with_vault(user_input)
        else:
            context = self.memory.get_context()

        prompt = user_input + extra_ctx
        if vault_ctx:
            prompt = f"{vault_ctx}\n\n---\nSai's question: {prompt}"

        use_code_model = parsed.intent == Intent.CODE
        if use_code_model:
            response = await self.brain.code_think(prompt, context=context)
        else:
            response = await self.brain.think(prompt, context=context)

        self.memory.add_message("assistant", response)
        self._emit("assistant", response)

        return response

    async def process_stream(self, user_input: str) -> AsyncGenerator[str, None]:
        self.memory.add_message("user", user_input)
        context = self.memory.get_context()
        full = ""
        async for chunk in self.brain.think_stream(user_input, context=context):
            full += chunk
            yield chunk
        self.memory.add_message("assistant", full)

    def speak(self, text: str) -> None:
        if self._speaker:
            self._speaker.say(text)

    def remember(self, key: str, value: str) -> None:
        self.memory.store_fact(key, value)

    def recall(self, query: str) -> str:
        return self.memory.search(query)

    def index_vault(self) -> dict:
        return self.memory.index_vault()

    async def greet(self) -> str:
        stats = self.monitor.get_stats()
        bat = stats.get("battery", {}) or {}
        greeting = (
            f"Good to see you, Sai. Systems online. "
            f"CPU at {stats['cpu']}%, RAM at {stats['ram']}%, "
            f"battery at {bat.get('percent', 100)}%"
            f"{'—charging' if bat.get('charging') else ''}. "
            f"Brain vault has {self.memory.get_stats().get('vault', {}).get('indexed_chunks', 0)} indexed notes. "
            f"All modules operational. What shall we work on?"
        )
        self._emit("assistant", greeting)
        if self._speaker:
            self._speaker.say(greeting)
        return greeting

    async def shutdown(self) -> None:
        logger.info("Shutting down JARVIS...")
        if self._voice_engine:
            self._voice_engine.stop()
        if self._speaker:
            self._speaker.stop()
        await self.brain.close()
        self._running = False
        logger.info("JARVIS offline.")
