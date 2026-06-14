"""JARVIS App Control — launch, close, manage applications"""
from __future__ import annotations
import logging
import subprocess
import shutil
from typing import Optional

logger = logging.getLogger("jarvis.system.apps")

APP_MAP: dict[str, list[str]] = {
    "vscode": ["code"],
    "code": ["code"],
    "terminal": ["gnome-terminal"],
    "brave": ["brave-browser"],
    "browser": ["brave-browser"],
    "chrome": ["google-chrome"],
    "firefox": ["firefox"],
    "files": ["nautilus"],
    "calculator": ["gnome-calculator"],
    "spotify": ["spotify"],
    "discord": ["discord"],
    "obsidian": ["obsidian"],
    "dbeaver": ["dbeaver-ce"],
    "postman": ["postman"],
    "slack": ["slack"],
    "telegram": ["telegram-desktop"],
}


class AppControl:
    def launch(self, app_name: str, args: list[str] | None = None) -> bool:
        name = app_name.lower().strip()
        cmd = APP_MAP.get(name, [name])
        if args:
            cmd = cmd + args

        if not shutil.which(cmd[0]):
            logger.warning("App not found: %s", cmd[0])
            return False

        try:
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            logger.info("Launched: %s", " ".join(cmd))
            return True
        except Exception as exc:
            logger.error("Launch failed for %s: %s", app_name, exc)
            return False

    def launch_in_dir(self, app_name: str, directory: str) -> bool:
        name = app_name.lower().strip()
        cmd = APP_MAP.get(name, [name]) + [directory]
        try:
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            logger.info("Launched %s in %s", app_name, directory)
            return True
        except Exception as exc:
            logger.error("Failed: %s", exc)
            return False

    def open_in_vscode(self, path: str) -> bool:
        return self.launch_in_dir("vscode", path)

    def open_url(self, url: str, browser: str = "brave-browser") -> bool:
        try:
            subprocess.Popen(
                [browser, url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except Exception as exc:
            logger.error("Failed to open URL: %s", exc)
            return False

    def run_command(self, cmd: str, shell: bool = True, capture: bool = True) -> tuple[int, str, str]:
        try:
            result = subprocess.run(
                cmd,
                shell=shell,
                capture_output=capture,
                text=True,
                timeout=30,
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return -1, "", "Command timed out"
        except Exception as exc:
            return -1, "", str(exc)

    def run_in_terminal(self, cmd: str) -> bool:
        try:
            subprocess.Popen(
                ["gnome-terminal", "--", "bash", "-c", f"{cmd}; exec bash"],
                start_new_session=True,
            )
            return True
        except Exception as exc:
            logger.error("Terminal run failed: %s", exc)
            return False
