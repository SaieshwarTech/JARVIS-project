"""JARVIS Task Scheduler — cron-like task automation"""
from __future__ import annotations
import asyncio
import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

logger = logging.getLogger("jarvis.automation.scheduler")


@dataclass
class ScheduledTask:
    name: str
    func: Callable
    interval_seconds: float
    last_run: float = field(default_factory=lambda: 0.0)
    enabled: bool = True
    run_count: int = 0
    description: str = ""


class TaskScheduler:
    def __init__(self) -> None:
        self._tasks: dict[str, ScheduledTask] = {}
        self._running = False
        self._thread: threading.Thread | None = None

    def add(self, name: str, func: Callable, interval_seconds: float, description: str = "") -> None:
        self._tasks[name] = ScheduledTask(
            name=name, func=func, interval_seconds=interval_seconds, description=description
        )
        logger.info("Scheduled task: %s (every %.0fs)", name, interval_seconds)

    def remove(self, name: str) -> None:
        self._tasks.pop(name, None)

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("Scheduler started with %d tasks", len(self._tasks))

    def stop(self) -> None:
        self._running = False

    def _run(self) -> None:
        while self._running:
            now = time.time()
            for task in list(self._tasks.values()):
                if not task.enabled:
                    continue
                if now - task.last_run >= task.interval_seconds:
                    task.last_run = now
                    task.run_count += 1
                    try:
                        if asyncio.iscoroutinefunction(task.func):
                            loop = asyncio.new_event_loop()
                            loop.run_until_complete(task.func())
                            loop.close()
                        else:
                            task.func()
                    except Exception as exc:
                        logger.error("Task %s error: %s", task.name, exc)
            time.sleep(1)

    def list_tasks(self) -> list[dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "interval_seconds": t.interval_seconds,
                "enabled": t.enabled,
                "run_count": t.run_count,
                "last_run": datetime.fromtimestamp(t.last_run).isoformat() if t.last_run else "never",
            }
            for t in self._tasks.values()
        ]
