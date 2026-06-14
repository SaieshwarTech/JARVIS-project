"""JARVIS Coding Agent — code analysis, generation, debugging, and review"""
from __future__ import annotations
import subprocess
from pathlib import Path
from agents.base_agent import BaseAgent


class CodingAgent(BaseAgent):
    name = "coding"
    description = "Analyzes, writes, debugs, and reviews code"

    async def execute(self, task: str, context: dict | None = None) -> str:
        ctx = context or {}
        file_path = ctx.get("file_path")
        repo_path = ctx.get("repo_path")

        enriched = task
        if file_path and Path(file_path).exists():
            try:
                code = Path(file_path).read_text(errors="replace")[:8000]
                enriched = f"File: {file_path}\n\n```\n{code}\n```\n\nTask: {task}"
            except Exception:
                pass
        elif repo_path and Path(repo_path).is_dir():
            structure = self._get_repo_structure(repo_path)
            enriched = f"Repository: {repo_path}\nStructure:\n{structure}\n\nTask: {task}"

        prompt = f"""You are a senior software engineer and architect.
Analyze this request and provide a precise, production-grade response.
{enriched}

Provide:
1. Clear explanation
2. Working code with type hints
3. Edge cases handled
4. Any improvements suggested"""

        return await self.brain.code_think(prompt)

    async def review(self, file_path: str) -> str:
        p = Path(file_path)
        if not p.exists():
            return f"File not found: {file_path}"
        code = p.read_text(errors="replace")[:10000]
        prompt = f"""Review this code for:
- Bugs and errors
- Security vulnerabilities
- Performance issues
- Code quality
- Missing error handling

File: {file_path}
```
{code}
```

Provide specific line numbers and fixes."""
        return await self.brain.code_think(prompt)

    async def generate_tests(self, file_path: str) -> str:
        p = Path(file_path)
        if not p.exists():
            return f"File not found: {file_path}"
        code = p.read_text(errors="replace")[:8000]
        lang = p.suffix.lstrip(".")
        prompt = f"""Write comprehensive unit tests for this {lang} code.
Use the standard testing framework for the language.
Cover edge cases, happy paths, and error scenarios.

```{lang}
{code}
```"""
        return await self.brain.code_think(prompt)

    async def explain(self, code_or_path: str) -> str:
        if Path(code_or_path).exists():
            code = Path(code_or_path).read_text(errors="replace")[:5000]
        else:
            code = code_or_path
        prompt = f"Explain this code clearly, step by step:\n```\n{code}\n```"
        return await self.brain.code_think(prompt)

    def _get_repo_structure(self, path: str, depth: int = 3) -> str:
        try:
            result = subprocess.run(
                ["find", path, "-maxdepth", str(depth), "-not", "-path", "*/.*", "-not", "-path", "*/node_modules/*"],
                capture_output=True, text=True, timeout=5
            )
            lines = result.stdout.strip().split("\n")[:50]
            return "\n".join(lines)
        except Exception:
            return "Unable to read structure"
