"""Automated tests for Meowdy Brain Phase 1 backend, parser, and v0->v1 migration."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from meowdy_brain import create_app
from meowdy_brain.parser import parse_capture
from scripts.migrate_v0_to_v1 import migrate

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def app_ctx(tmp_path: Path):
    db_file = tmp_path / "test_brain.db"
    app = create_app(
        {
            "TESTING": True,
            "DB_PATH": str(db_file),
            "PREVIEW_MODE": True,
            "AUTO_SEED": True,
        }
    )
    return app, app.test_client(), db_file


def test_parse_capture_plain_note():
    parsed = parse_capture("Remember to ask Maya about asymmetric trust ties")
    assert parsed["item_type"] == "note"
    assert parsed["content"] == "Remember to ask Maya about asymmetric trust ties"
    assert parsed["tags"] == []
    assert parsed["est_duration_min"] is None
    assert parsed["priority"] == 3
    assert parsed["tokens_found"] == []


def test_parse_capture_shorthand_tokens():
    parsed = parse_capture(
        "task: Pick up coffee beans #topic:household #mood:focused @grocery ~1.5h !2 +wf:errands"
    )
    assert parsed["item_type"] == "task"
    assert parsed["content"] == "Pick up coffee beans"
    assert parsed["est_duration_min"] == 90
    assert parsed["priority"] == 2
    assert parsed["location_role_hints"] == ["grocery"]
    assert parsed["workflow_hint"] == "errands"
    tag_pairs = {(t["facet"], t["name"]) for t in parsed["tags"]}
    assert ("topic", "household") in tag_pairs
    assert ("mood", "focused") in tag_pairs
    assert ("location_role", "grocery") in tag_pairs
    assert ("workflow", "errands") in tag_pairs


def test_healthz_and_bootstrap(app_ctx):
    _, client, _ = app_ctx
    hz = client.get("/healthz")
    assert hz.status_code == 200
    assert hz.get_json()["status"] == "ok"
    assert hz.get_json()["items"] == 8

    boot = client.get("/api/bootstrap")
    assert boot.status_code == 200
    data = boot.get_json()
    assert data["preview_mode"] is True
    assert data["counts"]["eligible"] == 4
    assert data["counts"]["blocked"] == 1
    assert len(data["plans"]) == 2
    assert len(data["workflow_templates"]) == 1


def test_capture_reflect_and_context_filter(app_ctx):
    _, client, _ = app_ctx

    # Capture with shorthand
    res = client.post(
        "/api/capture",
        json={"text": "Buy tea @grocery ~20m !1 #topic:household +wf:errands"},
    )
    assert res.status_code == 201
    created = res.get_json()["item"]
    assert created["status"] == "inbox"
    assert created["item_type"] == "task"
    assert created["est_duration_min"] == 20
    assert created["priority"] == 1
    assert created["workflow_id"] == 2

    # Promote via Reflect PATCH
    patch = client.patch(
        f"/api/items/{created['id']}",
        json={"status": "active", "min_energy": 2, "preferred_mood": "neutral"},
    )
    assert patch.status_code == 200
    assert patch.get_json()["item"]["status"] == "active"

    # Strict AND tag intersection (pim AND privacy -> seeded items 1 & 6)
    filt = client.get("/api/items?tags=pim,privacy")
    assert filt.status_code == 200
    ids = [i["id"] for i in filt.get_json()["items"]]
    assert sorted(ids) == [1, 6]

    # FTS5 search
    fts = client.get("/api/items?q=flashcards")
    assert fts.status_code == 200
    assert [i["id"] for i in fts.get_json()["items"]] == [4]


def test_dag_cycle_prevention(app_ctx):
    _, client, _ = app_ctx
    # Seed has: 2 depends on 1 (finish_to_start). Adding 1 depends on 2 creates a cycle!
    bad = client.post("/api/items/1/dependencies", json={"prior_item_id": 2})
    assert bad.status_code == 400
    assert "cycle" in bad.get_json()["error"].lower()

    # Self-loop must also be rejected
    self_loop = client.post("/api/items/2/dependencies", json={"prior_item_id": 2})
    assert self_loop.status_code == 400


def test_sim_state_and_now_shortlist(app_ctx):
    _, client, _ = app_ctx
    upd = client.post(
        "/api/state",
        json={
            "mood": "foggy",
            "energy_level": 2,
            "available_minutes": 20,
            "location_role_code": "transit_corridor",
        },
    )
    assert upd.status_code == 201
    now = upd.get_json()
    assert now["latest_state"]["mood"] == "foggy"
    # Flashcards (item 4: 15m, energy 1, foggy) should outrank Lab prep (item 2: 60m, energy 4)
    ranked_ids = [i["id"] for i in now["eligible_tasks"]]
    assert ranked_ids.index(4) < ranked_ids.index(2)


def test_instantiate_workflow_export_and_reset(app_ctx):
    _, client, _ = app_ctx
    inst = client.post(
        "/api/workflows/instantiate",
        json={"template_id": 1, "plan_id": 1, "name": "Week 8: Mobility"},
    )
    assert inst.status_code == 201
    assert len(inst.get_json()["created_item_ids"]) == 3

    exp = client.get("/api/export")
    assert exp.status_code == 200
    snapshot = json.loads(exp.data.decode("utf-8"))
    assert snapshot["schema_version"] == "1.0"
    assert len(snapshot["tables"]["items"]) == 11

    reset = client.post("/api/demo/reset")
    assert reset.status_code == 200
    assert client.get("/healthz").get_json()["items"] == 8


def test_demo_reset_disabled_outside_preview(tmp_path: Path):
    app = create_app(
        {
            "TESTING": True,
            "DB_PATH": str(tmp_path / "prod.db"),
            "PREVIEW_MODE": False,
            "AUTO_SEED": False,
        }
    )
    res = app.test_client().post("/api/demo/reset")
    assert res.status_code == 403


def test_v0_to_v1_migration(tmp_path: Path):
    v0_db = tmp_path / "legacy_v0.db"
    v1_db = tmp_path / "migrated_v1.db"

    conn = sqlite3.connect(str(v0_db))
    conn.executescript((REPO_ROOT / "schema.sql").read_text(encoding="utf-8"))
    conn.execute("INSERT INTO notes (content, created_at) VALUES ('Old note 1', '2025-08-09 19:00:00')")
    conn.execute("INSERT INTO notes (content, created_at) VALUES ('Old note 2', '2025-08-09 19:05:00')")
    conn.execute("INSERT INTO tags (name, description) VALUES ('Tech', 'Tech notes')")
    conn.execute("INSERT INTO tags (name, description) VALUES ('meta', 'Meta notes')")
    conn.execute("INSERT INTO note_tags (note_id, tag_id) VALUES (1, 1)")
    conn.execute("INSERT INTO note_tags (note_id, tag_id) VALUES (1, 2)")
    conn.execute("INSERT INTO moods (mood, intensity, notes) VALUES ('zesty', 8, 'Good energy')")
    conn.commit()
    conn.close()

    counts = migrate(v0_db, v1_db, force=True)
    assert counts == {"notes": 2, "tags": 2, "note_tags": 2, "moods": 1}

    dst = sqlite3.connect(str(v1_db))
    assert dst.execute("PRAGMA foreign_key_check;").fetchall() == []
    assert dst.execute("SELECT COUNT(*) FROM v_legacy_notes").fetchone()[0] == 2
    assert dst.execute("SELECT COUNT(*) FROM tags WHERE facet = 'topic'").fetchone()[0] == 2
    assert dst.execute("SELECT COUNT(*) FROM item_tags").fetchone()[0] == 2
    assert dst.execute("SELECT mood FROM moods").fetchone()[0] == "zesty"
    dst.close()
