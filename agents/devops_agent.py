"""JARVIS DevOps Agent — Docker, Git, deployments, CI/CD"""
from __future__ import annotations
import subprocess
from agents.base_agent import BaseAgent


class DevOpsAgent(BaseAgent):
    name = "devops"
    description = "Handles Docker, Git, deployments, and infrastructure"

    async def execute(self, task: str, context: dict | None = None) -> str:
        prompt = f"""You are a senior DevOps engineer.
Answer this DevOps/infrastructure question for Sai who uses:
- Ubuntu 25.10
- Docker {self._docker_version()}
- Git (GitHub)
- NVIDIA RTX 2050

Task: {task}

Provide exact commands, configurations, and best practices."""
        return await self.brain.think(prompt)

    async def git_status(self, repo_path: str) -> str:
        result = self._run(["git", "status", "--short"], cwd=repo_path)
        log = self._run(["git", "log", "--oneline", "-10"], cwd=repo_path)
        return f"Status:\n{result}\n\nRecent commits:\n{log}"

    async def docker_status(self) -> str:
        containers = self._run(["docker", "ps", "--format", "table {{.Names}}\t{{.Status}}\t{{.Ports}}"])
        images = self._run(["docker", "images", "--format", "table {{.Repository}}\t{{.Tag}}\t{{.Size}}"])
        return f"Running containers:\n{containers}\n\nImages:\n{images}"

    async def docker_compose_up(self, path: str) -> str:
        result = self._run(["docker", "compose", "up", "-d"], cwd=path)
        return result

    def _run(self, cmd: list[str], cwd: str | None = None) -> str:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=cwd)
            return r.stdout + r.stderr
        except Exception as exc:
            return str(exc)

    def _docker_version(self) -> str:
        try:
            r = subprocess.run(["docker", "--version"], capture_output=True, text=True)
            return r.stdout.strip()
        except Exception:
            return "unknown"
