"""JARVIS Intent Router — classifies and routes commands to agents"""
from __future__ import annotations
import re
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger("jarvis.router")


class Intent(str, Enum):
    CHAT = "chat"
    CODE = "code"
    SYSTEM = "system"
    FILE = "file"
    SEARCH = "search"
    AUTOMATE = "automate"
    DEVOPS = "devops"
    BUSINESS = "business"
    SEO = "seo"
    LEARNING = "learning"
    MEMORY = "memory"
    VISION = "vision"
    UNKNOWN = "unknown"


@dataclass
class ParsedIntent:
    intent: Intent
    confidence: float
    entities: dict
    raw: str
    agent: str


PATTERNS: list[tuple[Intent, list[str], str]] = [
    (Intent.CODE, [
        r"\b(code|fix|bug|debug|write|refactor|test|function|class|error|exception|import|module|deploy|build|compile)\b",
        r"\b(python|javascript|typescript|go|rust|java|kotlin|sql|bash|html|css|react|fastapi)\b",
    ], "coding_agent"),
    (Intent.DEVOPS, [
        r"\b(docker|kubernetes|k8s|deploy|container|pod|service|nginx|ci|cd|pipeline|jenkins|git|github|push|pull|commit|branch)\b",
    ], "devops_agent"),
    (Intent.SYSTEM, [
        r"\b(open|launch|close|kill|start|stop|install|uninstall|process|cpu|ram|memory|disk|battery|network|wifi)\b",
        r"\b(app|application|program|terminal|monitor|status)\b",
    ], "system_agent"),
    (Intent.FILE, [
        r"\b(file|folder|directory|read|write|delete|move|copy|rename|find|search|ls|mkdir)\b",
    ], "file_agent"),
    (Intent.SEARCH, [
        r"\b(search|find|look up|google|research|what is|who is|how to|explain|summarize)\b",
    ], "research_agent"),
    (Intent.BUSINESS, [
        r"\b(client|invoice|project|lead|sales|revenue|proposal|report|meeting|email|payment)\b",
    ], "business_agent"),
    (Intent.SEO, [
        r"\b(seo|keyword research|ranking|backlink|meta tag|sitemap|organic traffic|serp|search engine optimization)\b",
    ], "seo_agent"),
    (Intent.MEMORY, [
        r"\b(remember|forget|recall|note|save|store|what did|when did|who is sai)\b",
    ], "memory_agent"),
    (Intent.AUTOMATE, [
        r"\b(automate|schedule|every|recurring|workflow|task|cron|repeat|routine)\b",
    ], "automation_agent"),
    (Intent.VISION, [
        r"\b(screen|screenshot|look at|read this|ocr|image|window|what('s| is) on)\b",
    ], "vision_agent"),
    (Intent.LEARNING, [
        r"\b(learn|teach|explain|tutorial|course|understand|study|how does)\b",
    ], "learning_agent"),
]


def route(text: str) -> ParsedIntent:
    text_lower = text.lower().strip()
    best_intent = Intent.CHAT
    best_agent = "brain"
    best_score = 0.0

    for intent, patterns, agent in PATTERNS:
        score = 0
        for pattern in patterns:
            matches = re.findall(pattern, text_lower)
            score += len(matches)
        if score > best_score:
            best_score = score
            best_intent = intent
            best_agent = agent

    confidence = min(1.0, best_score * 0.3) if best_score > 0 else 0.5
    entities = _extract_entities(text_lower)

    logger.debug("Routed '%s' → %s (%.0f%%)", text[:50], best_intent, confidence * 100)
    return ParsedIntent(
        intent=best_intent,
        confidence=confidence,
        entities=entities,
        raw=text,
        agent=best_agent,
    )


def _extract_entities(text: str) -> dict:
    entities: dict = {}
    file_match = re.search(r"[\w./\\-]+\.\w{2,4}", text)
    if file_match:
        entities["file"] = file_match.group()
    url_match = re.search(r"https?://[^\s]+", text)
    if url_match:
        entities["url"] = url_match.group()
    return entities
