"""JARVIS Git Control — full Git operations"""
from __future__ import annotations
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger("jarvis.system.git")


class GitControl:
    def __init__(self, default_path: str | None = None) -> None:
        self._default = default_path or str(Path.home())

    def _run(self, args: list[str], cwd: str) -> dict:
        try:
            r = subprocess.run(
                ["git"] + args, capture_output=True, text=True,
                timeout=30, cwd=cwd,
            )
            return {
                "success": r.returncode == 0,
                "stdout": r.stdout.strip(),
                "stderr": r.stderr.strip(),
            }
        except Exception as exc:
            return {"success": False, "stdout": "", "stderr": str(exc)}

    def status(self, repo: str) -> str:
        r = self._run(["status", "--short", "--branch"], repo)
        log = self._run(["log", "--oneline", "-8"], repo)
        if not r["success"]:
            return f"Not a git repo or error: {r['stderr']}"
        return f"Status:\n{r['stdout']}\n\nRecent commits:\n{log['stdout']}"

    def diff(self, repo: str, staged: bool = False) -> str:
        args = ["diff", "--stat"] + (["--cached"] if staged else [])
        r = self._run(args, repo)
        return r["stdout"] or "No changes"

    def log(self, repo: str, n: int = 20) -> str:
        r = self._run(["log", "--oneline", f"-{n}", "--graph"], repo)
        return r["stdout"] or "No commits"

    def add(self, repo: str, files: str = ".") -> dict:
        return self._run(["add", files], repo)

    def commit(self, repo: str, message: str) -> dict:
        return self._run(["commit", "-m", message], repo)

    def push(self, repo: str, remote: str = "origin", branch: str = "") -> dict:
        args = ["push", remote]
        if branch:
            args.append(branch)
        return self._run(args, repo)

    def pull(self, repo: str) -> dict:
        return self._run(["pull"], repo)

    def branches(self, repo: str) -> str:
        r = self._run(["branch", "-a"], repo)
        return r["stdout"] or "No branches"

    def checkout(self, repo: str, branch: str, create: bool = False) -> dict:
        args = ["checkout"] + (["-b"] if create else []) + [branch]
        return self._run(args, repo)

    def clone(self, url: str, target: str) -> dict:
        try:
            r = subprocess.run(
                ["git", "clone", url, target],
                capture_output=True, text=True, timeout=120,
            )
            return {"success": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}
        except Exception as exc:
            return {"success": False, "stdout": "", "stderr": str(exc)}

    def stash(self, repo: str, pop: bool = False) -> dict:
        args = ["stash"] + (["pop"] if pop else [])
        return self._run(args, repo)

    def remotes(self, repo: str) -> str:
        r = self._run(["remote", "-v"], repo)
        return r["stdout"] or "No remotes"

    def find_repos(self, base: str | None = None) -> list[str]:
        base = base or str(Path.home())
        try:
            r = subprocess.run(
                ["find", base, "-name", ".git", "-maxdepth", "5", "-type", "d"],
                capture_output=True, text=True, timeout=10,
            )
            return [str(Path(p).parent) for p in r.stdout.strip().splitlines()]
        except Exception:
            return []
