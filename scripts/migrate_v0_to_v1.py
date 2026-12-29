#!/usr/bin/env python3
"""Migrate a legacy Meowdy Brain v0 SQLite DB (schema.sql) to v1 (unified_schema.sql).

Usage:
    python3 scripts/migrate_v0_to_v1.py --source data/v0.db --target data/meowdybrain.db
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from meowdy_brain.db import connect_db, init_db  # noqa: E402


def migrate(source_path: Path, target_path: Path, *, force: bool = False) -> dict[str, int]:
    """Copy v0 notes, tags, note_tags, and moods into a v1 unified SQLite DB."""
    if not source_path.exists():
        raise FileNotFoundError(f"Source v0 database not found: {source_path}")
    if target_path.exists() and force:
        for suffix in ("", "-wal", "-shm"):
            p = Path(f"{target_path}{suffix}")
            if p.exists():
                p.unlink()

    init_db(target_path, auto_seed=False)

    src = sqlite3.connect(str(source_path))
    src.row_factory = sqlite3.Row
    dst = connect_db(target_path)

    counts = {"notes": 0, "tags": 0, "note_tags": 0, "moods": 0}
    try:
        src_tables = {
            r[0]
            for r in src.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        }

        note_id_map: dict[int, int] = {}
        tag_id_map: dict[int, int] = {}

        if "notes" in src_tables:
            for row in src.execute("SELECT id, content, created_at FROM notes ORDER BY id"):
                content = row["content"]
                first_line = content.strip().splitlines()[0][:72] if content.strip() else "Untitled note"
                cur = dst.execute(
                    """
                    INSERT INTO items (item_type, title, content, status, source, created_at, updated_at)
                    VALUES ('note', ?, ?, 'inbox', 'manual', ?, ?)
                    """,
                    (first_line, content, row["created_at"], row["created_at"]),
                )
                note_id_map[int(row["id"])] = int(cur.lastrowid)
                counts["notes"] += 1

        if "tags" in src_tables:
            for row in src.execute("SELECT id, name, description FROM tags ORDER BY id"):
                name = str(row["name"]).strip().lower()
                existing = dst.execute(
                    "SELECT id FROM tags WHERE facet = 'topic' AND name = ?",
                    (name,),
                ).fetchone()
                if existing:
                    tag_id_map[int(row["id"])] = int(existing["id"])
                else:
                    cur = dst.execute(
                        "INSERT INTO tags (name, facet, description, is_shared) VALUES (?, 'topic', ?, 0)",
                        (name, row["description"]),
                    )
                    tag_id_map[int(row["id"])] = int(cur.lastrowid)
                    counts["tags"] += 1

        if "note_tags" in src_tables:
            for row in src.execute("SELECT note_id, tag_id FROM note_tags"):
                new_item_id = note_id_map.get(int(row["note_id"]))
                new_tag_id = tag_id_map.get(int(row["tag_id"]))
                if new_item_id is not None and new_tag_id is not None:
                    dst.execute(
                        "INSERT OR IGNORE INTO item_tags (item_id, tag_id, confidence, source) VALUES (?, ?, 1.0, 'manual')",
                        (new_item_id, new_tag_id),
                    )
                    counts["note_tags"] += 1

        if "moods" in src_tables:
            for row in src.execute("SELECT mood, intensity, notes, timestamp FROM moods ORDER BY id"):
                dst.execute(
                    "INSERT INTO moods (mood, intensity, notes, timestamp) VALUES (?, ?, ?, ?)",
                    (row["mood"], row["intensity"] or 5, row["notes"], row["timestamp"]),
                )
                counts["moods"] += 1

        dst.commit()
    finally:
        src.close()
        dst.close()

    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate Meowdy Brain v0 SQLite DB to v1 unified schema.")
    parser.add_argument("--source", required=True, type=Path, help="Path to legacy v0 SQLite database.")
    parser.add_argument("--target", required=True, type=Path, help="Path to destination v1 SQLite database.")
    parser.add_argument("--force", action="store_true", help="Overwrite target database if it already exists.")
    args = parser.parse_args()

    counts = migrate(args.source, args.target, force=args.force)
    print(
        "Migration complete:",
        f"notes={counts['notes']}",
        f"tags={counts['tags']}",
        f"note_tags={counts['note_tags']}",
        f"moods={counts['moods']}",
    )


if __name__ == "__main__":
    main()
