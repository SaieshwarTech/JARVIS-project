"""JARVIS Memory Manager — short-term, long-term, vector, and Brain vault"""
from __future__ import annotations
import logging
import sqlite3
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger("jarvis.memory")

DEFAULT_DB = Path(__file__).parent.parent / "data" / "jarvis.db"
SHORT_TERM_LIMIT = 50


class MemoryManager:
    def __init__(self, config: dict | None = None) -> None:
        self.config = config or {}
        db_path = Path(self.config.get("db_path", DEFAULT_DB))
        db_path.parent.mkdir(parents=True, exist_ok=True)

        self._short: deque[dict] = deque(maxlen=self.config.get("short_term_limit", SHORT_TERM_LIMIT))
        self._db = sqlite3.connect(str(db_path), check_same_thread=False)
        self._init_db()

        self._chroma = None
        self._chroma_collection = None
        self._vault: Any = None

        if self.config.get("vector_search_enabled", True):
            self._init_chroma()

    def _init_db(self) -> None:
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'active',
                path TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                project_id INTEGER,
                created_at TEXT NOT NULL,
                completed_at TEXT
            );
        """)
        self._db.commit()

    def _init_chroma(self) -> None:
        try:
            import chromadb
            chroma_path = str(self.config.get("chroma_path",
                Path(__file__).parent.parent / "data" / "chroma"))
            self._chroma = chromadb.PersistentClient(path=chroma_path)
            self._chroma_collection = self._chroma.get_or_create_collection(
                name="jarvis_memory",
                metadata={"description": "JARVIS conversation memory"},
            )

            from memory.brain_vault import BrainVault
            vault_path = self.config.get("vault_path", "/home/saieshwar/Documents/Brain/sai-brain")
            self._vault = BrainVault(self._chroma, vault_path)
            logger.info("Memory Manager + Brain Vault initialized")
        except ImportError:
            logger.warning("ChromaDB not installed")
        except Exception as exc:
            logger.error("ChromaDB init error: %s", exc)

    def index_vault(self, force: bool = False) -> dict:
        if not self._vault:
            return {"error": "Vault not initialized"}
        return self._vault.index(force_reindex=force)

    def search_vault(self, query: str, n: int = 4) -> list[dict]:
        if not self._vault:
            return []
        return self._vault.search(query, n)

    def add_message(self, role: str, content: str) -> None:
        ts = datetime.now().isoformat()
        self._short.append({"role": role, "content": content, "timestamp": ts})
        cur = self._db.cursor()
        cur.execute(
            "INSERT INTO messages (role, content, timestamp) VALUES (?,?,?)",
            (role, content, ts),
        )
        self._db.commit()
        if self._chroma_collection and role == "user" and len(content) > 20:
            try:
                self._chroma_collection.add(
                    documents=[content],
                    metadatas=[{"role": role, "timestamp": ts}],
                    ids=[f"{ts}-{abs(hash(content)) % 100000}"],
                )
            except Exception:
                pass

    def get_context(self, n: int = 20) -> list[dict]:
        msgs = list(self._short)[-n:]
        return [{"role": m["role"], "content": m["content"]} for m in msgs]

    def get_context_with_vault(self, query: str, n: int = 20) -> tuple[list[dict], str]:
        context = self.get_context(n)
        vault_ctx = ""
        if self._vault:
            results = self._vault.search(query, n=4)
            if results:
                vault_ctx = self._vault.format_for_context(results)
        return context, vault_ctx

    def store_fact(self, key: str, value: str, category: str = "general") -> None:
        ts = datetime.now().isoformat()
        cur = self._db.cursor()
        cur.execute(
            """INSERT INTO facts (key, value, category, created_at, updated_at)
               VALUES (?,?,?,?,?)
               ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
            (key, value, category, ts, ts),
        )
        self._db.commit()

    def get_fact(self, key: str) -> str | None:
        row = self._db.execute("SELECT value FROM facts WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def search(self, query: str, n: int = 5) -> str:
        results = []
        rows = self._db.execute(
            "SELECT key, value FROM facts WHERE key LIKE ? OR value LIKE ? LIMIT ?",
            (f"%{query}%", f"%{query}%", n),
        ).fetchall()
        for key, val in rows:
            results.append(f"[Fact] {key}: {val}")
        if self._chroma_collection:
            try:
                res = self._chroma_collection.query(query_texts=[query], n_results=min(n, 5))
                for doc in res.get("documents", [[]])[0]:
                    results.append(f"[Memory] {doc[:200]}")
            except Exception:
                pass
        return "\n".join(results) if results else "No relevant memories found."

    def get_recent_messages(self, n: int = 20) -> list[dict]:
        rows = self._db.execute(
            "SELECT role, content, timestamp FROM messages ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()
        return [{"role": r[0], "content": r[1], "timestamp": r[2]} for r in reversed(rows)]

    def clear_short_term(self) -> None:
        self._short.clear()

    def get_stats(self) -> dict[str, Any]:
        msg_count = self._db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        fact_count = self._db.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
        vault_stats = self._vault.stats() if self._vault else {}
        return {
            "short_term": len(self._short),
            "total_messages": msg_count,
            "facts": fact_count,
            "vector_search": self._chroma_collection is not None,
            "vault": vault_stats,
        }
