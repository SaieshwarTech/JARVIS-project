"""JARVIS Business Agent — clients, projects, invoices, leads, revenue"""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from agents.base_agent import BaseAgent

DB_PATH = Path(__file__).parent.parent / "data" / "jarvis.db"


class BusinessAgent(BaseAgent):
    name = "business"
    description = "Tracks clients, projects, leads, invoices, and business ops"

    def _db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                company TEXT,
                notes TEXT,
                status TEXT DEFAULT 'active',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER,
                amount REAL,
                currency TEXT DEFAULT 'INR',
                status TEXT DEFAULT 'pending',
                description TEXT,
                due_date TEXT,
                paid_date TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                company TEXT,
                source TEXT,
                status TEXT DEFAULT 'new',
                value REAL,
                notes TEXT,
                created_at TEXT NOT NULL
            );
        """)
        conn.commit()
        return conn

    async def execute(self, task: str, context: dict | None = None) -> str:
        prompt = f"""You are a business operations assistant for Sai, who runs an AI/software agency.
Help with this business task. Be specific, actionable, and professional.

Task: {task}

If tracking/data is needed, say what info is required.
If a report is needed, provide structured data."""
        return await self.brain.think(prompt)

    async def add_client(self, name: str, email: str = "", company: str = "", notes: str = "") -> str:
        conn = self._db()
        ts = datetime.now().isoformat()
        conn.execute(
            "INSERT INTO clients (name, email, company, notes, created_at) VALUES (?,?,?,?,?)",
            (name, email, company, notes, ts),
        )
        conn.commit()
        self.remember(f"client_{name}", f"Client: {name}, Email: {email}, Company: {company}")
        return f"Client '{name}' added."

    async def list_clients(self) -> str:
        conn = self._db()
        rows = conn.execute("SELECT name, email, company, status FROM clients").fetchall()
        if not rows:
            return "No clients yet."
        lines = [f"• {r['name']} — {r['company']} ({r['email']}) [{r['status']}]" for r in rows]
        return "Clients:\n" + "\n".join(lines)

    async def add_lead(self, name: str, company: str = "", source: str = "", value: float = 0, notes: str = "") -> str:
        conn = self._db()
        ts = datetime.now().isoformat()
        conn.execute(
            "INSERT INTO leads (name, company, source, value, notes, created_at) VALUES (?,?,?,?,?,?)",
            (name, company, source, value, notes, ts),
        )
        conn.commit()
        return f"Lead '{name}' from {company} added (₹{value:,.0f})."

    async def revenue_summary(self) -> str:
        conn = self._db()
        rows = conn.execute("SELECT SUM(amount), currency, status FROM invoices GROUP BY status").fetchall()
        total_paid = conn.execute("SELECT SUM(amount) FROM invoices WHERE status='paid'").fetchone()[0] or 0
        total_pending = conn.execute("SELECT SUM(amount) FROM invoices WHERE status='pending'").fetchone()[0] or 0
        return (
            f"Revenue Summary:\n"
            f"  Paid: ₹{total_paid:,.2f}\n"
            f"  Pending: ₹{total_pending:,.2f}\n"
            f"  Total: ₹{total_paid + total_pending:,.2f}"
        )
