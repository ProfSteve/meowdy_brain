"""SQLite 3 database helpers for Meowdy Brain v1 unified schema."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schema" / "unified_schema.sql"
SEED_PATH = REPO_ROOT / "schema" / "seed_example.sql"

EXPORT_TABLES = (
    "task_classes",
    "location_roles",
    "task_class_location_roles",
    "places",
    "place_roles",
    "user_place_roles",
    "corridors",
    "mobility_signals",
    "plans",
    "workflow_templates",
    "workflow_template_steps",
    "workflows",
    "items",
    "item_dependencies",
    "tags",
    "item_tags",
    "moods",
    "state_snapshots",
    "circles",
    "contacts",
    "circle_members",
    "disclosure_policies",
    "disclosure_log",
)


def connect_db(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection configured with FK enforcement and dict-like rows."""
    path = Path(db_path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db(db_path: str | Path, auto_seed: bool = False) -> None:
    """Ensure the unified v1 schema exists and optionally seed empty DBs."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = connect_db(db_path)
    try:
        conn.executescript(schema_sql)
        conn.commit()

        if auto_seed:
            item_count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
            tag_count = conn.execute("SELECT COUNT(*) FROM tags").fetchone()[0]
            if item_count == 0 and tag_count == 0:
                seed_sql = SEED_PATH.read_text(encoding="utf-8")
                conn.executescript(seed_sql)
                conn.commit()
    finally:
        conn.close()


def reset_demo_db(db_path: str | Path) -> None:
    """Delete local SQLite files and re-initialize with example seed data."""
    base = Path(db_path)
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(f"{base}{suffix}")
        if candidate.exists():
            os.remove(candidate)
    init_db(base, auto_seed=True)


def would_create_cycle(conn: sqlite3.Connection, item_id: int, prior_item_id: int) -> bool:
    """Return True if adding (item_id depends on prior_item_id) introduces a cycle (INV-TIM-01)."""
    if item_id == prior_item_id:
        return True

    row = conn.execute(
        """
        WITH RECURSIVE ancestors(id) AS (
            SELECT prior_item_id FROM item_dependencies WHERE item_id = ?
            UNION
            SELECT d.prior_item_id
            FROM item_dependencies d
            JOIN ancestors a ON d.item_id = a.id
        )
        SELECT 1 FROM ancestors WHERE id = ? LIMIT 1
        """,
        (prior_item_id, item_id),
    ).fetchone()
    return row is not None


def export_snapshot(conn: sqlite3.Connection) -> dict[str, Any]:
    """Export all relational tables into a JSON-serializable snapshot dictionary."""
    data: dict[str, Any] = {}
    for table in EXPORT_TABLES:
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
        data[table] = [dict(r) for r in rows]
    return {
        "schema_version": "1.0",
        "ontology_namespace": "https://meowdy.org/ontology/brain#",
        "tables": data,
    }
