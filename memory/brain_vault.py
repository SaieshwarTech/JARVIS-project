"""JARVIS Brain Vault — Obsidian vault indexer and searcher"""
from __future__ import annotations
import hashlib
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("jarvis.memory.vault")

VAULT_PATH = Path("/home/saieshwar/Documents/Brain/sai-brain")
COLLECTION_NAME = "brain_vault"


class BrainVault:
    def __init__(self, chroma_client: Any, vault_path: str | None = None) -> None:
        self._client = chroma_client
        self._vault = Path(vault_path or VAULT_PATH)
        self._collection = None
        self._indexed_count = 0
        self._init_collection()

    def _init_collection(self) -> None:
        try:
            self._collection = self._client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"description": "Sai's Obsidian Brain vault", "source": str(self._vault)},
            )
            count = self._collection.count()
            logger.info("Brain vault collection ready (%d documents indexed)", count)
            self._indexed_count = count
        except Exception as exc:
            logger.error("Brain vault init error: %s", exc)

    def index(self, force_reindex: bool = False) -> dict[str, int]:
        if not self._vault.exists():
            logger.error("Vault not found: %s", self._vault)
            return {"error": 1, "indexed": 0}

        md_files = list(self._vault.rglob("*.md"))
        logger.info("Found %d markdown files in Brain vault", len(md_files))

        added = 0
        skipped = 0
        errors = 0

        for md_file in md_files:
            try:
                result = self._index_file(md_file, force_reindex)
                if result == "added":
                    added += 1
                elif result == "skipped":
                    skipped += 1
            except Exception as exc:
                logger.warning("Error indexing %s: %s", md_file.name, exc)
                errors += 1

        self._indexed_count = self._collection.count() if self._collection else 0
        logger.info("Indexing complete: added=%d skipped=%d errors=%d total=%d",
                    added, skipped, errors, self._indexed_count)

        return {"added": added, "skipped": skipped, "errors": errors, "total": self._indexed_count}

    def _index_file(self, path: Path, force: bool) -> str:
        content = path.read_text(encoding="utf-8", errors="replace")
        if not content.strip():
            return "skipped"

        doc_id = self._file_id(path)
        content_hash = hashlib.md5(content.encode()).hexdigest()

        if not force and self._collection:
            existing = self._collection.get(ids=[doc_id])
            if existing["ids"] and existing["metadatas"]:
                if existing["metadatas"][0].get("hash") == content_hash:
                    return "skipped"

        chunks = self._chunk(content, path)
        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}-{i}"
            try:
                self._collection.upsert(
                    documents=[chunk["text"]],
                    metadatas=[{
                        "file": str(path.relative_to(self._vault)),
                        "title": path.stem,
                        "folder": path.parent.name,
                        "hash": content_hash,
                        "chunk": i,
                    }],
                    ids=[chunk_id],
                )
            except Exception as exc:
                logger.debug("Chunk upsert error: %s", exc)

        return "added"

    def _chunk(self, content: str, path: Path) -> list[dict]:
        title = path.stem
        frontmatter = self._parse_frontmatter(content)
        body = re.sub(r"^---[\s\S]*?---\n", "", content, count=1)

        sections = re.split(r"\n#{1,3} ", body)
        chunks = []

        header = f"# {title}\n"
        if frontmatter:
            header += f"Tags: {frontmatter.get('tags', '')}\n"

        for section in sections:
            if not section.strip():
                continue
            text = header + section.strip()
            if len(text) > 2000:
                parts = [text[i:i+1500] for i in range(0, len(text), 1400)]
                for part in parts:
                    chunks.append({"text": part})
            else:
                chunks.append({"text": text})

        if not chunks:
            chunks = [{"text": header + body[:1500]}]

        return chunks

    def _parse_frontmatter(self, content: str) -> dict:
        match = re.match(r"^---\n([\s\S]*?)\n---", content)
        if not match:
            return {}
        result = {}
        for line in match.group(1).splitlines():
            if ":" in line:
                k, _, v = line.partition(":")
                result[k.strip()] = v.strip()
        return result

    def _file_id(self, path: Path) -> str:
        rel = str(path.relative_to(self._vault))
        return hashlib.md5(rel.encode()).hexdigest()

    def search(self, query: str, n: int = 5) -> list[dict]:
        if not self._collection or self._indexed_count == 0:
            return []
        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=min(n, self._indexed_count),
            )
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]
            output = []
            for doc, meta, dist in zip(docs, metas, distances):
                output.append({
                    "content": doc,
                    "title": meta.get("title", ""),
                    "file": meta.get("file", ""),
                    "folder": meta.get("folder", ""),
                    "relevance": round(1 - dist, 3),
                })
            return output
        except Exception as exc:
            logger.error("Vault search error: %s", exc)
            return []

    def format_for_context(self, results: list[dict]) -> str:
        if not results:
            return ""
        lines = ["[JARVIS Brain Vault Context — from Sai's notes]:"]
        for r in results:
            lines.append(f"\n📄 {r['title']} ({r['folder']})")
            lines.append(r["content"][:500])
        return "\n".join(lines)

    def stats(self) -> dict:
        count = self._collection.count() if self._collection else 0
        files = len(list(self._vault.rglob("*.md"))) if self._vault.exists() else 0
        return {"indexed_chunks": count, "vault_files": files, "vault_path": str(self._vault)}
