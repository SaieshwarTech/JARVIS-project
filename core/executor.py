"""JARVIS Action Executor — translates intent into real system actions"""
from __future__ import annotations
import json
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.brain import JarvisBrain
    from core.router import ParsedIntent, Intent

logger = logging.getLogger("jarvis.executor")

APP_ALIASES: dict[str, str] = {
    "vscode": "vscode", "vs code": "vscode", "code editor": "vscode", "code": "vscode",
    "brave": "brave", "browser": "brave", "chrome": "brave", "web": "brave",
    "terminal": "terminal", "gnome-terminal": "terminal", "console": "terminal",
    "obsidian": "obsidian", "notes": "obsidian", "vault": "obsidian",
    "discord": "discord",
    "telegram": "telegram",
    "spotify": "spotify", "music": "spotify",
    "files": "files", "file manager": "files", "nautilus": "files",
    "calculator": "calculator",
    "postman": "postman",
    "dbeaver": "dbeaver", "database": "dbeaver",
    "slack": "slack",
}

OPEN_RE = re.compile(
    r"\b(open|launch|start|run|show)\s+(?:up\s+)?([\w\s]+?)(?:\s+(?:please|now|for me))?\s*$",
    re.IGNORECASE,
)
CLOSE_RE = re.compile(r"\b(close|kill|quit|stop)\s+([\w\s]+)", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s]+")


class ActionResult:
    def __init__(self, executed: bool, summary: str, data: dict | None = None) -> None:
        self.executed = executed
        self.summary = summary
        self.data = data or {}

    def __bool__(self) -> bool:
        return self.executed


class ActionExecutor:
    def __init__(self) -> None:
        from system_control.app_control import AppControl
        from system_control.terminal_control import TerminalControl
        from system_control.monitor import SystemMonitor
        from system_control.git_control import GitControl
        from system_control.docker_control import DockerControl

        self.apps = AppControl()
        self.terminal = TerminalControl(safe_mode=True)
        self.monitor = SystemMonitor()
        self.git = GitControl()
        self.docker = DockerControl()

    async def execute(self, text: str, parsed: "ParsedIntent", brain: "JarvisBrain") -> ActionResult:
        """Try to execute the user's request directly. Returns ActionResult(executed=False) if no action matched."""
        from core.router import Intent

        text_lower = text.lower().strip()

        # --- App launching ---
        m = OPEN_RE.search(text_lower)
        if m:
            app_guess = m.group(2).strip()
            app_key = self._resolve_app(app_guess)
            if app_key:
                ok = self.apps.launch(app_key)
                if ok:
                    return ActionResult(True, f"Launching {app_key}. Opening now, Sai.")
                return ActionResult(True, f"Couldn't find {app_key} installed. Check if it's in PATH.")

        # --- URL opening ---
        url_m = URL_RE.search(text)
        if url_m and any(w in text_lower for w in ["open", "go to", "visit", "browse", "load"]):
            self.apps.open_url(url_m.group())
            return ActionResult(True, f"Opening {url_m.group()} in Brave.")

        # --- System stats ---
        if any(w in text_lower for w in ["cpu", "ram", "memory usage", "disk usage", "battery", "system stats", "how much memory", "resource"]):
            stats = self.monitor.get_stats()
            bat = stats.get("battery") or {}
            lines = [
                f"CPU: {stats['cpu']}%",
                f"RAM: {stats['ram']}% ({stats['ram_used_gb']}GB / {stats['ram_total_gb']}GB)",
                f"Disk: {stats['disk']}% ({stats['disk_used_gb']}GB / {stats['disk_total_gb']}GB used)",
            ]
            if bat:
                lines.append(f"Battery: {bat['percent']}% {'(charging)' if bat.get('charging') else '(on battery)'}")
            return ActionResult(True, "\n".join(lines), stats)

        # --- Docker status ---
        if parsed.intent == Intent.DEVOPS and any(w in text_lower for w in ["docker ps", "containers", "docker status", "running containers"]):
            out = self.docker.ps()
            return ActionResult(True, f"Docker containers:\n{out}")

        # --- Git status ---
        if parsed.intent == Intent.DEVOPS and any(w in text_lower for w in ["git status", "git log", "commits", "branch"]):
            repo = parsed.entities.get("path", str(Path.home() / "Projects"))
            status = self.git.status(repo)
            return ActionResult(True, f"Git status for {repo}:\n{status}")

        # --- File read ---
        if parsed.intent == Intent.FILE:
            file_path = parsed.entities.get("file")
            if file_path and any(w in text_lower for w in ["read", "show", "cat", "open", "what's in", "content"]):
                p = Path(file_path)
                if p.exists() and p.is_file():
                    try:
                        content = p.read_text(errors="replace")[:4000]
                        return ActionResult(True, f"Contents of {file_path}:\n```\n{content}\n```")
                    except Exception as exc:
                        return ActionResult(True, f"Couldn't read {file_path}: {exc}")

        # --- Shell command from LLM (for complex requests) ---
        if parsed.intent in (Intent.SYSTEM, Intent.FILE, Intent.DEVOPS) and not self._is_question(text_lower):
            cmd_result = await self._llm_command(text, brain)
            if cmd_result:
                return cmd_result

        return ActionResult(False, "")

    async def _llm_command(self, text: str, brain: "JarvisBrain") -> ActionResult | None:
        """Ask the LLM to generate a shell command, then execute it."""
        prompt = (
            "You are a Linux command generator. The user is on Ubuntu 25.10.\n"
            "Output ONLY a JSON object with one key 'cmd' containing the shell command to run.\n"
            "If no command is needed or appropriate, output: {\"cmd\": \"\"}\n"
            "Examples:\n"
            '  "show disk usage" → {"cmd": "df -h"}\n'
            '  "list processes" → {"cmd": "ps aux --sort=-%cpu | head -20"}\n'
            '  "how much free memory" → {"cmd": "free -h"}\n'
            '  "who is sai" → {"cmd": ""}\n\n'
            f"User request: {text}\n\nJSON:"
        )
        try:
            raw = await brain.fast_think(prompt)
            raw = raw.strip()
            # Extract JSON even if LLM adds noise
            json_m = re.search(r'\{[^}]+\}', raw)
            if not json_m:
                return None
            data = json.loads(json_m.group())
            cmd = data.get("cmd", "").strip()
            if not cmd:
                return None

            result = self.terminal.run(cmd, timeout=15)
            if result["success"]:
                output = result["stdout"].strip() or "(done)"
                return ActionResult(True, f"```\n$ {cmd}\n{output}\n```", {"cmd": cmd, "output": output})
            else:
                err = result.get("error") or result.get("stderr", "")
                logger.warning("LLM command failed: %s → %s", cmd, err)
                return None
        except Exception as exc:
            logger.debug("LLM command generation failed: %s", exc)
            return None

    def _resolve_app(self, guess: str) -> str | None:
        guess = guess.strip().lower()
        if guess in APP_ALIASES:
            return APP_ALIASES[guess]
        for key in APP_ALIASES:
            if guess in key or key in guess:
                return APP_ALIASES[key]
        return None

    def _is_question(self, text: str) -> bool:
        question_words = ("what", "who", "why", "how", "when", "where", "explain", "tell me", "describe", "is there", "can you")
        return text.endswith("?") or text.startswith(question_words)
