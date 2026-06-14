"""JARVIS Base Agent"""
from __future__ import annotations
import logging
from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    name: str = "base"
    description: str = "Base agent"

    def __init__(self, brain: Any, memory: Any) -> None:
        self.brain = brain
        self.memory = memory
        self.logger = logging.getLogger(f"jarvis.agent.{self.name}")

    @abstractmethod
    async def execute(self, task: str, context: dict | None = None) -> str:
        ...

    async def think(self, prompt: str) -> str:
        return await self.brain.think(prompt)

    def remember(self, key: str, value: str) -> None:
        self.memory.store_fact(key, value, category=self.name)

    def recall(self, query: str) -> str:
        return self.memory.search(query)

    def log(self, msg: str) -> None:
        self.logger.info(msg)
