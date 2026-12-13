
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

from app.config import settings


# Persistent SQLite registry
REGISTRY_PATH = Path("data/embedding_registry.db")
REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)


PROVIDERS = {
    "gemini": {
        "model": settings.GEMINI_EMBEDDING_MODEL,
        "dimension": settings.GEMINI_EMBEDDING_DIM,
        "collection": settings.GEMINI_COLLECTION,
    },
    "sentence-transformers": {
        "model": settings.FALLBACK_EMBEDDING_MODEL,
        "dimension": settings.FALLBACK_EMBEDDING_DIM,
        "collection": settings.FALLBACK_COLLECTION,
    },
}


def get_connection():
    return sqlite3.connect(REGISTRY_PATH)


def initialize_registry():
    """Create registry table and register both embedding providers."""

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS embedding_registry (
                provider TEXT PRIMARY KEY,
                model_name TEXT NOT NULL,
                dimension INTEGER NOT NULL,
                collection_name TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                document_count INTEGER DEFAULT 0,
                updated_at TEXT
            )
        """)

        for provider, config in PROVIDERS.items():

            conn.execute("""
                INSERT OR IGNORE INTO embedding_registry (
                    provider,
                    model_name,
                    dimension,
                    collection_name,
                    status,
                    document_count,
                    updated_at
                )
                VALUES (?, ?, ?, ?, 'pending', 0, ?)
            """, (
                provider,
                config["model"],
                config["dimension"],
                config["collection"],
                datetime.now(timezone.utc).isoformat()
            ))


def update_provider_status(
    provider: str,
    status: str,
    document_count: int = None
):
    """Update the indexing status of a provider."""

    allowed_statuses = {
        "pending",
        "indexing",
        "ready",
        "failed"
    }

    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")

    if status not in allowed_statuses:
        raise ValueError(f"Invalid status: {status}")

    with get_connection() as conn:

        if document_count is None:

            conn.execute("""
                UPDATE embedding_registry
                SET status = ?, updated_at = ?
                WHERE provider = ?
            """, (
                status,
                datetime.now(timezone.utc).isoformat(),
                provider
            ))

        else:

            conn.execute("""
                UPDATE embedding_registry
                SET status = ?,
                    document_count = ?,
                    updated_at = ?
                WHERE provider = ?
            """, (
                status,
                document_count,
                datetime.now(timezone.utc).isoformat(),
                provider
            ))


def get_provider_info(provider: str) -> dict | None:
    """Get saved configuration and status for a provider."""

    with get_connection() as conn:

        conn.row_factory = sqlite3.Row

        result = conn.execute("""
            SELECT *
            FROM embedding_registry
            WHERE provider = ?
        """, (provider,)).fetchone()

        return dict(result) if result else None


def is_collection_ready(provider: str) -> bool:
    """Check whether a provider's index is ready for retrieval."""

    info = get_provider_info(provider)

    return bool(
        info
        and info["status"] == "ready"
        and info["document_count"] > 0
    )


def get_all_providers() -> list[dict]:
    """Return the status of all registered providers."""

    with get_connection() as conn:

        conn.row_factory = sqlite3.Row

        results = conn.execute("""
            SELECT *
            FROM embedding_registry
            ORDER BY provider
        """).fetchall()

        return [dict(row) for row in results]


# Initialize registry when this module is imported
initialize_registry()
