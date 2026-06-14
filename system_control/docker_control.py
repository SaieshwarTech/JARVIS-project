"""JARVIS Docker Control — containers, images, compose"""
from __future__ import annotations
import logging
import subprocess
from typing import Any

logger = logging.getLogger("jarvis.system.docker")


class DockerControl:
    def _run(self, args: list[str], timeout: int = 30) -> dict:
        try:
            r = subprocess.run(
                ["docker"] + args, capture_output=True, text=True, timeout=timeout,
            )
            return {"success": r.returncode == 0, "output": r.stdout.strip() + r.stderr.strip()}
        except FileNotFoundError:
            return {"success": False, "output": "Docker not installed"}
        except Exception as exc:
            return {"success": False, "output": str(exc)}

    def ps(self, all_containers: bool = False) -> str:
        args = ["ps", "--format", "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"]
        if all_containers:
            args.insert(1, "-a")
        r = self._run(args)
        return r["output"] or "No containers running"

    def images(self) -> str:
        r = self._run(["images", "--format", "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedSince}}"])
        return r["output"] or "No images"

    def start(self, name: str) -> dict:
        return self._run(["start", name])

    def stop(self, name: str) -> dict:
        return self._run(["stop", name])

    def restart(self, name: str) -> dict:
        return self._run(["restart", name])

    def logs(self, name: str, tail: int = 50) -> str:
        r = self._run(["logs", "--tail", str(tail), name], timeout=10)
        return r["output"] or "No logs"

    def exec(self, name: str, cmd: str) -> dict:
        return self._run(["exec", name, "sh", "-c", cmd])

    def stats(self) -> str:
        r = self._run(["stats", "--no-stream", "--format",
                        "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}"])
        return r["output"] or "No containers"

    def compose_up(self, path: str, detach: bool = True) -> dict:
        args = ["compose", "-f", path, "up"]
        if detach:
            args.append("-d")
        try:
            r = subprocess.run(["docker"] + args, capture_output=True, text=True, timeout=120, cwd=path.rsplit("/", 1)[0] if "/" in path else ".")
            return {"success": r.returncode == 0, "output": r.stdout + r.stderr}
        except Exception as exc:
            return {"success": False, "output": str(exc)}

    def compose_down(self, path: str) -> dict:
        try:
            r = subprocess.run(
                ["docker", "compose", "-f", path, "down"],
                capture_output=True, text=True, timeout=60,
            )
            return {"success": r.returncode == 0, "output": r.stdout + r.stderr}
        except Exception as exc:
            return {"success": False, "output": str(exc)}

    def pull(self, image: str) -> dict:
        return self._run(["pull", image], timeout=300)

    def system_df(self) -> str:
        r = self._run(["system", "df"])
        return r["output"]

    def prune(self, force: bool = False) -> dict:
        if not force:
            return {"success": False, "output": "Requires force=True (destructive operation)"}
        return self._run(["system", "prune", "-f"])
