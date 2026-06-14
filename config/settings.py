"""JARVIS Settings Manager"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any
import yaml

JARVIS_ROOT = Path(__file__).parent.parent
CONFIG_PATH = JARVIS_ROOT / "config" / "jarvis.yaml"


class Settings:
    _instance: "Settings | None" = None
    _config: dict[str, Any] = {}

    def __new__(cls) -> "Settings":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load()
        return cls._instance

    def _load(self) -> None:
        with open(CONFIG_PATH) as f:
            self._config = yaml.safe_load(f)

    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split(".")
        val = self._config
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k, default)
            else:
                return default
        return val

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        return self._config.get(name, {})


settings = Settings()
