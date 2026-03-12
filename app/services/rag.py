"""RAG cultural knowledge base service using SQLite FTS5."""

import logging
import sqlite3
from typing import Any

logger = logging.getLogger(__name__)


def init_rag_db(db_path: str) -> None:
    """Create the FTS5 virtual table if it does not exist."""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS cultural_knowledge "
            "USING fts5(category, title, content, tags)"
        )
        conn.commit()
    finally:
        conn.close()


def search_cultural_context(
    db_path: str, query: str, limit: int = 5
) -> list[dict[str, Any]]:
    """Search the knowledge base using FTS5 MATCH with BM25 ranking.

    Returns list of dicts with title, content, rank. Empty list if no matches.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            "SELECT title, content, rank FROM cultural_knowledge "
            "WHERE cultural_knowledge MATCH ? "
            "ORDER BY rank LIMIT ?",
            (query, limit),
        )
        return [dict(row) for row in cursor.fetchall()]
    except Exception:
        # Table may not exist yet or query may be invalid
        return []
    finally:
        conn.close()


def add_knowledge(
    db_path: str, category: str, title: str, content: str, tags: str
) -> None:
    """Insert a knowledge entry into the FTS5 table."""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO cultural_knowledge(category, title, content, tags) "
            "VALUES (?, ?, ?, ?)",
            (category, title, content, tags),
        )
        conn.commit()
    finally:
        conn.close()


def store_generated_scene(db_path: str, scene: dict) -> None:
    """Store a generated scene as knowledge for future retrieval."""
    description = scene.get("description", "")
    prompt = scene.get("sd_prompt", "")
    characters = scene.get("characters", "")
    content = f"{description}. Prompt: {prompt}. Characters: {characters}"
    tags = " ".join(
        [
            word
            for word in (description + " " + prompt).split()
            if len(word) > 3
        ][:20]
    )
    add_knowledge(db_path, "generated_scene", description[:100], content, tags)
