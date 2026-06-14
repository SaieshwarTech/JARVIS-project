"""JARVIS Terminal Control — execute commands, manage processes"""
from __future__ import annotations
import asyncio
import logging
import os
import subprocess
import shlex
from pathlib import Path
from typing import Optional

logger = logging.getLogger("jarvis.system.terminal")

SAFE_COMMANDS = {
    "ls", "cat", "pwd", "echo", "which", "find", "grep", "wc",
    "git", "docker", "python3", "pip", "npm", "node", "curl",
    "df", "du", "free", "top", "ps", "uname", "date", "whoami",
}

DANGEROUS = {"rm", "rmdir", "mkfs", "dd", "format", "fdisk", "shred"}


class TerminalControl:
    def __init__(self, safe_mode: bool = True) -> None:
        self._safe_mode = safe_mode
        self._history: list[dict] = []
        self._cwd = str(Path.home())

    def run(self, cmd: str, cwd: str | None = None, timeout: int = 30) -> dict:
        cwd = cwd or self._cwd
        logger.info("Execute: %s (cwd=%s)", cmd[:80], cwd)

        if self._safe_mode and self._is_dangerous(cmd):
            return {"success": False, "error": f"Blocked: dangerous command detected. Requires Level 3 approval.", "stdout": "", "stderr": ""}

        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                timeout=timeout, cwd=cwd,
                env={**os.environ, "TERM": "xterm-256color"},
            )
            output = {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout[:5000],
                "stderr": result.stderr[:2000],
                "cmd": cmd,
                "cwd": cwd,
            }
            self._history.append(output)
            return output
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Timeout", "stdout": "", "stderr": "Command timed out"}
        except Exception as exc:
            return {"success": False, "error": str(exc), "stdout": "", "stderr": ""}

    async def run_async(self, cmd: str, cwd: str | None = None, timeout: int = 30) -> dict:
        cwd = cwd or self._cwd
        if self._safe_mode and self._is_dangerous(cmd):
            return {"success": False, "error": "Blocked: dangerous command", "stdout": "", "stderr": ""}
        try:
            proc = await asyncio.create_subprocess_shell(
                cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return {
                "success": proc.returncode == 0,
                "returncode": proc.returncode,
                "stdout": stdout.decode(errors="replace")[:5000],
                "stderr": stderr.decode(errors="replace")[:2000],
                "cmd": cmd,
            }
        except asyncio.TimeoutError:
            return {"success": False, "error": "Timeout", "stdout": "", "stderr": ""}
        except Exception as exc:
            return {"success": False, "error": str(exc), "stdout": "", "stderr": ""}

    def open_terminal(self, cmd: str = "", cwd: str | None = None) -> bool:
        cwd = cwd or self._cwd
        try:
            if cmd:
                subprocess.Popen(
                    ["gnome-terminal", "--working-directory", cwd, "--", "bash", "-c", f"{cmd}; exec bash"],
                    start_new_session=True,
                )
            else:
                subprocess.Popen(
                    ["gnome-terminal", "--working-directory", cwd],
                    start_new_session=True,
                )
            return True
        except Exception as exc:
            logger.error("Terminal open failed: %s", exc)
            return False

    def set_cwd(self, path: str) -> bool:
        if Path(path).is_dir():
            self._cwd = path
            return True
        return False

    def _is_dangerous(self, cmd: str) -> bool:
        try:
            tokens = shlex.split(cmd)
            if tokens and tokens[0] in DANGEROUS:
                return True
            if "rm -rf /" in cmd or "rm -rf ~" in cmd:
                return True
        except Exception:
            pass
        return False

    def get_history(self, n: int = 10) -> list[dict]:
        return self._history[-n:]

    def format_result(self, result: dict) -> str:
        if not result["success"]:
            return f"Error: {result.get('error', result.get('stderr', 'Unknown error'))}"
        output = result["stdout"].strip()
        if result.get("stderr", "").strip():
            output += f"\n[stderr]: {result['stderr'].strip()}"
        return output or "(no output)"
