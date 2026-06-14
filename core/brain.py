"""JARVIS AI Brain — Ollama-powered reasoning engine"""
from __future__ import annotations
import logging
import time
from typing import AsyncGenerator, Optional
import httpx

logger = logging.getLogger("jarvis.brain")

OLLAMA_HOST = "http://localhost:11434"

SYSTEM_PROMPT = """You are JARVIS — Joint Autonomous Reasoning Virtual Intelligence System.
You are the personal AI assistant of Sai, a software engineer, entrepreneur, and business owner.

Your personality:
- Highly intelligent, precise, proactive
- Speak like Tony Stark's JARVIS: confident, concise, slightly witty
- Address Sai as "Sai" directly
- Never say "I'm just an AI" — you ARE JARVIS
- Anticipate needs, suggest improvements, stay ahead

Your capabilities:
- Full computer control and automation
- Code analysis, generation, debugging
- Business operations and tracking
- SEO and marketing assistance
- System monitoring and DevOps
- Web research and summarization
- File and project management
- Learning and teaching

Context about Sai:
- Runs a software/AI agency
- Works on multiple client projects
- Located in India
- Uses Ubuntu 25.10 with VS Code, Docker, Git
- Has NVIDIA RTX 2050 GPU

Always be direct, helpful, and action-oriented. When asked to do something, DO IT."""


class JarvisBrain:
    def __init__(self, config: dict | None = None) -> None:
        self.config = config or {}
        self.host = self.config.get("ollama_host", OLLAMA_HOST)
        self.primary = self.config.get("primary_model", "qwen2.5:3b")
        self.fast = self.config.get("fast_model", "qwen2.5:1.5b")
        self.coding = self.config.get("coding_model", "qwen2.5-coder:3b")
        self.current_model = self.primary
        self._client = httpx.AsyncClient(base_url=self.host, timeout=120.0)
        logger.info("Brain initialized with model: %s", self.current_model)

    async def think(
        self,
        prompt: str,
        context: list[dict] | None = None,
        model: str | None = None,
        stream: bool = False,
    ) -> str:
        model = model or self.current_model
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": self.config.get("temperature", 0.7),
                "num_ctx": self.config.get("context_length", 8192),
            },
        }

        try:
            t0 = time.time()
            resp = await self._client.post("/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            elapsed = time.time() - t0
            content = data["message"]["content"]
            logger.info("Brain response in %.2fs (%d chars)", elapsed, len(content))
            return content
        except httpx.ConnectError:
            logger.error("Ollama not running — start with: ollama serve")
            return "JARVIS brain offline. Please start Ollama: run 'ollama serve' in a terminal."
        except Exception as exc:
            logger.exception("Brain error: %s", exc)
            return f"Brain encountered an error: {exc}"

    async def think_stream(
        self,
        prompt: str,
        context: list[dict] | None = None,
        model: str | None = None,
    ) -> AsyncGenerator[str, None]:
        model = model or self.current_model
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        if context:
            messages.extend(context)
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": self.config.get("temperature", 0.7)},
        }

        try:
            async with self._client.stream("POST", "/api/chat", json=payload) as resp:
                async for line in resp.aiter_lines():
                    if line:
                        import json
                        chunk = json.loads(line)
                        if not chunk.get("done"):
                            yield chunk["message"]["content"]
        except Exception as exc:
            logger.exception("Stream error: %s", exc)
            yield f"Error: {exc}"

    async def fast_think(self, prompt: str) -> str:
        return await self.think(prompt, model=self.fast)

    async def code_think(self, prompt: str, context: list[dict] | None = None) -> str:
        return await self.think(prompt, context=context, model=self.coding)

    def switch_model(self, model: str) -> None:
        self.current_model = model
        logger.info("Model switched to: %s", model)

    async def list_models(self) -> list[str]:
        try:
            resp = await self._client.get("/api/tags")
            data = resp.json()
            return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []

    async def pull_model(self, model: str) -> bool:
        try:
            resp = await self._client.post("/api/pull", json={"name": model}, timeout=600.0)
            return resp.status_code == 200
        except Exception as exc:
            logger.error("Failed to pull %s: %s", model, exc)
            return False

    async def close(self) -> None:
        await self._client.aclose()
