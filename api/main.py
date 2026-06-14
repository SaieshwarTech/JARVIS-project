"""JARVIS FastAPI Backend — all phases"""
from __future__ import annotations
import asyncio
import logging
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from core.jarvis import JARVIS
from system_control.monitor import SystemMonitor
from system_control.terminal_control import TerminalControl
from system_control.git_control import GitControl
from system_control.docker_control import DockerControl

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger("jarvis.api")

jarvis: JARVIS | None = None
monitor: SystemMonitor | None = None
terminal: TerminalControl | None = None
git: GitControl | None = None
docker: DockerControl | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    global jarvis, monitor, terminal, git, docker
    logger.info("Starting JARVIS...")
    try:
        import yaml
        config = yaml.safe_load((ROOT / "config" / "jarvis.yaml").read_text())
    except Exception:
        config = {}

    jarvis = JARVIS(config)
    monitor = SystemMonitor()
    monitor.start_background()
    terminal = TerminalControl(safe_mode=True)
    git = GitControl()
    docker = DockerControl()

    # Auto-index vault in background
    asyncio.get_event_loop().run_in_executor(None, jarvis.index_vault)
    logger.info("JARVIS online. Serving Sai.")
    yield
    if jarvis:
        await jarvis.shutdown()
    logger.info("JARVIS offline.")


app = FastAPI(title="JARVIS", description="AI Operating System for Sai", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ── Models ──────────────────────────────────────────────────────────
class ChatReq(BaseModel):
    message: str
    stream: bool = False
    use_vault: bool = True

class MemReq(BaseModel):
    key: str
    value: str

class CmdReq(BaseModel):
    command: str
    cwd: str | None = None

class GitReq(BaseModel):
    repo: str
    action: str
    args: dict = {}


# ── Core ──────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"name": "JARVIS", "version": "1.0.0", "status": "online", "owner": "Sai"}

@app.get("/health")
async def health():
    return {"status": "healthy", "ts": time.time(), "model": jarvis.brain.current_model if jarvis else "N/A"}

@app.post("/chat")
async def chat(req: ChatReq):
    if not jarvis:
        raise HTTPException(503, "JARVIS not initialized")
    if req.stream:
        async def gen():
            async for chunk in jarvis.process_stream(req.message):
                yield f"data: {chunk}\n\n"
        return StreamingResponse(gen(), media_type="text/event-stream")
    resp = await jarvis.process(req.message, use_vault=req.use_vault)
    return {"response": resp, "ts": time.time()}

@app.get("/greet")
async def greet():
    if not jarvis:
        raise HTTPException(503)
    return {"greeting": await jarvis.greet()}


# ── System ──────────────────────────────────────────────────────────
@app.get("/system/stats")
async def system_stats():
    return monitor.get_stats() if monitor else {}

@app.get("/system/processes")
async def system_procs():
    return {"processes": monitor.get_processes() if monitor else []}

@app.post("/system/command")
async def run_command(req: CmdReq):
    if not terminal:
        raise HTTPException(503)
    result = terminal.run(req.command, cwd=req.cwd)
    return result

@app.post("/system/terminal/open")
async def open_terminal(req: CmdReq):
    if not terminal:
        raise HTTPException(503)
    ok = terminal.open_terminal(req.command)
    return {"opened": ok}


# ── Memory ──────────────────────────────────────────────────────────
@app.get("/memory/stats")
async def mem_stats():
    return jarvis.memory.get_stats() if jarvis else {}

@app.get("/memory/recent")
async def mem_recent(n: int = 20):
    return {"messages": jarvis.memory.get_recent_messages(n) if jarvis else []}

@app.post("/memory/store")
async def mem_store(req: MemReq):
    if jarvis:
        jarvis.remember(req.key, req.value)
    return {"stored": True}

@app.get("/memory/search")
async def mem_search(q: str):
    return {"result": jarvis.recall(q) if jarvis else ""}

@app.get("/memory/vault/search")
async def vault_search(q: str, n: int = 5):
    if not jarvis:
        raise HTTPException(503)
    results = jarvis.memory.search_vault(q, n=n)
    return {"results": results}

@app.post("/memory/vault/index")
async def vault_index(bg: BackgroundTasks):
    if not jarvis:
        raise HTTPException(503)
    bg.add_task(jarvis.index_vault)
    return {"status": "indexing_started"}


# ── Git ──────────────────────────────────────────────────────────────
@app.get("/git/repos")
async def git_repos():
    return {"repos": git.find_repos() if git else []}

@app.get("/git/status")
async def git_status(repo: str):
    return {"status": git.status(repo) if git else ""}

@app.get("/git/log")
async def git_log(repo: str, n: int = 20):
    return {"log": git.log(repo, n) if git else ""}

@app.post("/git/commit")
async def git_commit(req: GitReq):
    if not git:
        raise HTTPException(503)
    msg = req.args.get("message", "JARVIS commit")
    git.add(req.repo)
    result = git.commit(req.repo, msg)
    return result


# ── Docker ──────────────────────────────────────────────────────────
@app.get("/docker/ps")
async def docker_ps():
    return {"output": docker.ps() if docker else ""}

@app.get("/docker/images")
async def docker_images():
    return {"output": docker.images() if docker else ""}

@app.get("/docker/logs/{name}")
async def docker_logs(name: str, tail: int = 50):
    return {"logs": docker.logs(name, tail) if docker else ""}

@app.post("/docker/start/{name}")
async def docker_start(name: str):
    return docker.start(name) if docker else {}

@app.post("/docker/stop/{name}")
async def docker_stop(name: str):
    return docker.stop(name) if docker else {}


# ── Vision ──────────────────────────────────────────────────────────
@app.get("/vision/screenshot")
async def take_screenshot():
    try:
        from vision.analyzer import VisionAnalyzer
        va = VisionAnalyzer()
        b64 = va.screenshot_b64()
        return {"screenshot": b64, "available": b64 is not None}
    except Exception as exc:
        return {"error": str(exc), "available": False}

@app.get("/vision/ocr")
async def do_ocr():
    try:
        from vision.analyzer import VisionAnalyzer
        va = VisionAnalyzer()
        text = va.ocr_screenshot()
        return {"text": text}
    except Exception as exc:
        return {"error": str(exc)}

@app.get("/vision/analyze")
async def analyze_screen(question: str = "What am I looking at?"):
    if not jarvis:
        raise HTTPException(503)
    try:
        from vision.analyzer import VisionAnalyzer
        va = VisionAnalyzer()
        result = await va.analyze_screen(jarvis.brain, question)
        return {"analysis": result}
    except Exception as exc:
        return {"error": str(exc)}


# ── Models ──────────────────────────────────────────────────────────
@app.get("/models")
async def list_models():
    if not jarvis:
        raise HTTPException(503)
    return {"models": await jarvis.brain.list_models(), "current": jarvis.brain.current_model}

@app.post("/models/{model}/switch")
async def switch_model(model: str):
    if not jarvis:
        raise HTTPException(503)
    jarvis.brain.switch_model(model)
    return {"switched_to": model}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8765, reload=False)
