"""JARVIS Core Tests"""
import asyncio
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from core.router import route, Intent
from memory.memory_manager import MemoryManager
from system_control.monitor import SystemMonitor


def test_router_code_intent():
    result = route("fix the bug in my python code")
    assert result.intent == Intent.CODE

def test_router_devops_intent():
    result = route("show me docker container status")
    assert result.intent == Intent.DEVOPS

def test_router_business_intent():
    result = route("add a new client invoice")
    assert result.intent == Intent.BUSINESS

def test_router_seo_intent():
    result = route("do seo keyword research for my website")
    assert result.intent == Intent.SEO

def test_router_system_intent():
    result = route("open vscode")
    assert result.intent == Intent.SYSTEM

def test_memory_store_recall():
    m = MemoryManager({"db_path": "/tmp/jarvis_test.db", "vector_search_enabled": False})
    m.store_fact("test_key", "test_value")
    result = m.get_fact("test_key")
    assert result == "test_value"

def test_memory_messages():
    m = MemoryManager({"db_path": "/tmp/jarvis_test.db", "vector_search_enabled": False})
    m.add_message("user", "hello jarvis")
    m.add_message("assistant", "hello sai")
    ctx = m.get_context()
    assert len(ctx) >= 2
    assert ctx[-2]["role"] == "user"
    assert ctx[-1]["role"] == "assistant"

def test_system_monitor():
    monitor = SystemMonitor()
    stats = monitor.get_stats()
    assert "cpu" in stats
    assert "ram" in stats
    assert "disk" in stats

def test_memory_search():
    m = MemoryManager({"db_path": "/tmp/jarvis_test.db", "vector_search_enabled": False})
    m.store_fact("owner_name", "Sai")
    result = m.search("owner")
    assert "Sai" in result or "owner" in result.lower()
