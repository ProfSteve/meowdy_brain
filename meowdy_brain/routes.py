"""Flask routes and JSON API for Meowdy Brain Phase 1."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from typing import Any

from flask import Blueprint, Response, current_app, g, jsonify, render_template, request

from .db import connect_db, export_snapshot, reset_demo_db, would_create_cycle
from .parser import VALID_FACETS, parse_capture

web_bp = Blueprint("web", __name__)
api_bp = Blueprint("api", __name__, url_prefix="/api")

VALID_ITEM_TYPES = {"note", "task", "event"}
VALID_STATUSES = {"inbox", "active", "scheduled", "in_progress", "completed", "deferred", "abandoned"}
VALID_VISIBILITIES = {"private", "circle", "plaza_ephemeral"}
VALID_DEPENDENCY_TYPES = {"finish_to_start", "start_to_start", "soft_prefers"}
VALID_TRAVEL_MODES = {"walk", "bike", "scooter", "transit", "drive", "carpool"}


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect_db(current_app.config["DB_PATH"])
    return g.db


def close_db(_exc: BaseException | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _sanitize_fts_query(raw_query: str) -> str:
    """Convert raw user search text into safe quoted FTS5 terms."""
    tokens = re.findall(r"[A-Za-z0-9_]+", raw_query.strip())
    if not tokens:
        return ""
    return " ".join(f'"{tok}"*' for tok in tokens[:12])


def _get_or_create_tag(conn: sqlite3.Connection, name: str, facet: str = "topic") -> int:
    clean_name = name.strip().lower()
    clean_facet = facet if facet in VALID_FACETS else "topic"
    row = conn.execute(
        "SELECT id FROM tags WHERE facet = ? AND name = ?",
        (clean_facet, clean_name),
    ).fetchone()
    if row:
        return int(row["id"])
    cur = conn.execute(
        "INSERT INTO tags (name, facet, is_shared) VALUES (?, ?, ?)",
        (clean_name, clean_facet, 1 if clean_facet in {"location_role", "civic"} else 0),
    )
    return int(cur.lastrowid)


def _fetch_tags_map(conn: sqlite3.Connection, item_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    if not item_ids:
        return {}
    placeholders = ",".join("?" for _ in item_ids)
    rows = conn.execute(
        f"""
        SELECT it.item_id, t.id, t.name, t.facet, t.parent_id, t.color, t.is_shared,
               it.confidence, it.source
        FROM item_tags it
        JOIN tags t ON t.id = it.tag_id
        WHERE it.item_id IN ({placeholders})
        ORDER BY t.facet, t.name
        """,
        item_ids,
    ).fetchall()
    result: dict[int, list[dict[str, Any]]] = {}
    for r in rows:
        result.setdefault(int(r["item_id"]), []).append(dict(r))
    return result


def _hydrate_items(conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    items = [dict(r) for r in rows]
    tags_map = _fetch_tags_map(conn, [int(i["id"]) for i in items])
    for item in items:
        item["tags"] = tags_map.get(int(item["id"]), [])
    return items


def _fetch_item_detail(conn: sqlite3.Connection, item_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT i.*, w.name AS workflow_name, tc.code AS task_class_code, tc.name AS task_class_name
        FROM items i
        LEFT JOIN workflows w     ON w.id = i.workflow_id
        LEFT JOIN task_classes tc ON tc.id = i.task_class_id
        WHERE i.id = ?
        """,
        (item_id,),
    ).fetchone()
    if not row:
        return None
    item = dict(row)
    item["tags"] = _fetch_tags_map(conn, [item_id]).get(item_id, [])
    item["dependencies"] = [
        dict(r)
        for r in conn.execute(
            """
            SELECT d.prior_item_id, d.dependency_type, p.title AS prior_title,
                   p.status AS prior_status, p.item_type AS prior_item_type
            FROM item_dependencies d
            JOIN items p ON p.id = d.prior_item_id
            WHERE d.item_id = ?
            ORDER BY p.id
            """,
            (item_id,),
        ).fetchall()
    ]
    return item


def _query_items(
    conn: sqlite3.Connection,
    *,
    status: str | None = None,
    item_type: str | None = None,
    workflow_id: int | None = None,
    tags_param: str | None = None,
    search_q: str | None = None,
) -> list[dict[str, Any]]:
    where: list[str] = []
    params: list[Any] = []
    joins: list[str] = [
        "LEFT JOIN workflows w ON w.id = i.workflow_id",
        "LEFT JOIN task_classes tc ON tc.id = i.task_class_id",
    ]
    order_by = "ORDER BY i.created_at DESC, i.id DESC"

    if status and status in VALID_STATUSES:
        where.append("i.status = ?")
        params.append(status)

    if item_type and item_type in VALID_ITEM_TYPES:
        where.append("i.item_type = ?")
        params.append(item_type)

    if workflow_id is not None:
        where.append("i.workflow_id = ?")
        params.append(workflow_id)

    if search_q:
        fts_expr = _sanitize_fts_query(search_q)
        if fts_expr:
            joins.append("JOIN items_fts ON items_fts.rowid = i.id")
            where.append("items_fts MATCH ?")
            params.append(fts_expr)
            order_by = "ORDER BY bm25(items_fts), i.id DESC"

    raw_tags = [t.strip().lower() for t in (tags_param or "").split(",") if t.strip()]
    if raw_tags:
        tag_clauses: list[str] = []
        tag_params: list[Any] = []
        for raw_tag in dict.fromkeys(raw_tags):
            if ":" in raw_tag:
                facet_part, name_part = raw_tag.split(":", 1)
                tag_clauses.append("(t.facet = ? AND lower(t.name) = ?)")
                tag_params.extend([facet_part.strip(), name_part.strip()])
            else:
                tag_clauses.append("lower(t.name) = ?")
                tag_params.append(raw_tag)
        unique_count = len(tag_clauses)
        where.append(
            f"""
            i.id IN (
                SELECT it.item_id
                FROM item_tags it
                JOIN tags t ON t.id = it.tag_id
                WHERE {' OR '.join(tag_clauses)}
                GROUP BY it.item_id
                HAVING COUNT(DISTINCT t.id) = ?
            )
            """
        )
        params.extend(tag_params)
        params.append(unique_count)

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    sql = f"""
        SELECT i.*, w.name AS workflow_name, tc.code AS task_class_code, tc.name AS task_class_name
        FROM items i
        {' '.join(joins)}
        {where_sql}
        {order_by}
    """
    rows = conn.execute(sql, params).fetchall()
    return _hydrate_items(conn, rows)


def _compute_now_shortlist(
    conn: sqlite3.Connection,
    *,
    tags_param: str | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], list[dict[str, Any]]]:
    state_row = conn.execute("SELECT * FROM v_latest_state").fetchone()
    state = dict(state_row) if state_row else None

    eligible_rows = conn.execute(
        "SELECT * FROM v_eligible_tasks ORDER BY priority ASC, due_at IS NULL, due_at ASC, id ASC"
    ).fetchall()
    eligible_items = [dict(r) for r in eligible_rows]
    item_ids = [int(i["id"]) for i in eligible_items]
    tags_map = _fetch_tags_map(conn, item_ids)

    # Filter by Context Stack tags (AND intersection) if requested
    raw_tags = [t.strip().lower() for t in (tags_param or "").split(",") if t.strip()]
    if raw_tags:
        filtered: list[dict[str, Any]] = []
        for item in eligible_items:
            itags = tags_map.get(int(item["id"]), [])
            keys = {f"{t['facet']}:{t['name'].lower()}" for t in itags}
            names = {t["name"].lower() for t in itags}
            if all((rt in keys if ":" in rt else rt in names) for rt in raw_tags):
                filtered.append(item)
        eligible_items = filtered

    # Role/place matches lookup
    matches_map: dict[int, list[dict[str, Any]]] = {}
    for m in conn.execute(
        "SELECT * FROM v_location_role_matches ORDER BY suitability_score DESC"
    ).fetchall():
        matches_map.setdefault(int(m["item_id"]), []).append(dict(m))

    # Active corridor cells (if present)
    corridor_cells: set[str] = set()
    if state and state.get("active_corridor_id"):
        crow = conn.execute(
            "SELECT grid_cells_json FROM corridors WHERE id = ?",
            (state["active_corridor_id"],),
        ).fetchone()
        if crow and crow["grid_cells_json"]:
            try:
                corridor_cells = set(json.loads(crow["grid_cells_json"]))
            except (TypeError, ValueError):
                corridor_cells = set()

    ranked: list[dict[str, Any]] = []
    avail_min = state.get("available_minutes") if state else None
    energy = state.get("energy_level") if state else None
    mood = (state.get("mood") or "").lower() if state else ""
    cur_role = (state.get("current_location_role_code") or "").lower() if state else ""

    for item in eligible_items:
        iid = int(item["id"])
        item["tags"] = tags_map.get(iid, [])
        item["place_matches"] = matches_map.get(iid, [])

        score = 6 - int(item.get("priority") or 3)  # base 1..5
        reasons: list[str] = []
        fits_time = True
        fits_energy = True

        dur = item.get("est_duration_min")
        if avail_min is not None and dur is not None:
            if dur <= avail_min:
                score += 2
                reasons.append(f"Fits {avail_min}m window ({dur}m)")
            else:
                fits_time = False
                score -= 4
                reasons.append(f"Longer than {avail_min}m window ({dur}m)")

        min_e = item.get("min_energy")
        if energy is not None and min_e is not None:
            if min_e <= energy:
                score += 2
                reasons.append(f"Energy OK ({min_e}≤{energy})")
            else:
                fits_energy = False
                score -= 3
                reasons.append(f"Needs energy {min_e} (now {energy})")

        pref_mood = (item.get("preferred_mood") or "").lower()
        if mood and pref_mood and pref_mood == mood:
            score += 3
            reasons.append(f"Matches mood: {mood}")

        matched_roles = {pm["location_role_code"] for pm in item["place_matches"]}
        if cur_role and cur_role in matched_roles:
            score += 4
            reasons.append(f"Matches role: {cur_role}")

        corridor_hits = [
            pm["place_label"]
            for pm in item["place_matches"]
            if pm.get("place_scope") == "public_place" and pm.get("grid_cell_id") in corridor_cells
        ]
        if corridor_hits:
            score += 3
            reasons.append(f"On corridor: {corridor_hits[0]}")

        item["fit_score"] = score
        item["fits_time"] = fits_time
        item["fits_energy"] = fits_energy
        item["fit_reasons"] = reasons
        ranked.append(item)

    ranked.sort(key=lambda x: (-x["fit_score"], x["priority"], x["id"]))

    # Blocked tasks (active/scheduled tasks with at least one incomplete finish_to_start prior)
    blocked_rows = conn.execute(
        """
        SELECT i.id, i.title, i.content, i.status, i.priority, i.workflow_id,
               w.name AS workflow_name,
               GROUP_CONCAT(p.title || ' (' || p.status || ')', ', ') AS blocked_by
        FROM items i
        JOIN item_dependencies d ON d.item_id = i.id AND d.dependency_type = 'finish_to_start'
        JOIN items p             ON p.id = d.prior_item_id AND p.status != 'completed'
        LEFT JOIN workflows w    ON w.id = i.workflow_id
        WHERE i.item_type = 'task'
          AND i.status IN ('inbox', 'active', 'scheduled')
        GROUP BY i.id
        ORDER BY i.priority ASC, i.id ASC
        """
    ).fetchall()
    blocked = [dict(r) for r in blocked_rows]
    return state, ranked, blocked


# =============================================================================
# Web Routes
# =============================================================================


@web_bp.get("/")
def index() -> str:
    return render_template(
        "index.html",
        preview_mode=bool(current_app.config["PREVIEW_MODE"]),
    )


@web_bp.get("/healthz")
def healthz() -> Response:
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
    return jsonify(
        {
            "status": "ok",
            "items": int(count),
            "preview_mode": bool(current_app.config["PREVIEW_MODE"]),
        }
    )


# =============================================================================
# API Routes
# =============================================================================


@api_bp.get("/bootstrap")
def bootstrap() -> Response:
    conn = get_db()
    state, eligible, blocked = _compute_now_shortlist(conn)
    all_items = _query_items(conn)
    inbox_items = [i for i in all_items if i["status"] == "inbox"]

    tags = [
        dict(r)
        for r in conn.execute(
            """
            SELECT t.*, COUNT(it.item_id) AS item_count
            FROM tags t
            LEFT JOIN item_tags it ON it.tag_id = t.id
            GROUP BY t.id
            ORDER BY t.facet, COALESCE(t.parent_id, 0), t.name
            """
        ).fetchall()
    ]

    plans = [
        dict(r)
        for r in conn.execute(
            """
            SELECT p.*, h.workflow_count, h.total_items, h.completed_items,
                   h.completion_rate, h.health_status
            FROM plans p
            LEFT JOIN v_plan_health h ON h.plan_id = p.id
            ORDER BY p.status, p.id
            """
        ).fetchall()
    ]

    workflows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT w.*, p.name AS plan_name,
                   COUNT(DISTINCT i.id) AS item_count,
                   SUM(CASE WHEN i.status = 'completed' THEN 1 ELSE 0 END) AS completed_count
            FROM workflows w
            LEFT JOIN plans p ON p.id = w.plan_id
            LEFT JOIN items i ON i.workflow_id = w.id
            GROUP BY w.id
            ORDER BY w.start_date DESC, w.id DESC
            """
        ).fetchall()
    ]

    templates = []
    for tpl in conn.execute("SELECT * FROM workflow_templates ORDER BY id").fetchall():
        d = dict(tpl)
        d["steps"] = [
            dict(s)
            for s in conn.execute(
                "SELECT * FROM workflow_template_steps WHERE template_id = ? ORDER BY relative_day_offset, id",
                (tpl["id"],),
            ).fetchall()
        ]
        templates.append(d)

    task_classes = [dict(r) for r in conn.execute("SELECT * FROM task_classes ORDER BY name").fetchall()]
    location_roles = [dict(r) for r in conn.execute("SELECT * FROM location_roles ORDER BY name").fetchall()]
    places = [dict(r) for r in conn.execute("SELECT id, name, city, plus_code, grid_cell_id FROM places ORDER BY name").fetchall()]
    corridors = [dict(r) for r in conn.execute("SELECT * FROM corridors ORDER BY id").fetchall()]
    mobility_signals = [dict(r) for r in conn.execute("SELECT * FROM mobility_signals ORDER BY observed_at DESC LIMIT 10").fetchall()]
    recent_moods = [dict(r) for r in conn.execute("SELECT * FROM moods ORDER BY timestamp DESC, id DESC LIMIT 10").fetchall()]

    counts = {
        "inbox": len(inbox_items),
        "eligible": len(eligible),
        "blocked": len(blocked),
        "completed": sum(1 for i in all_items if i["status"] == "completed"),
        "notes": sum(1 for i in all_items if i["item_type"] == "note"),
        "tasks": sum(1 for i in all_items if i["item_type"] == "task"),
        "events": sum(1 for i in all_items if i["item_type"] == "event"),
        "total": len(all_items),
    }

    return jsonify(
        {
            "preview_mode": bool(current_app.config["PREVIEW_MODE"]),
            "counts": counts,
            "inbox_items": inbox_items,
            "eligible_tasks": eligible,
            "blocked_tasks": blocked,
            "all_items": all_items,
            "tags": tags,
            "plans": plans,
            "workflows": workflows,
            "workflow_templates": templates,
            "task_classes": task_classes,
            "location_roles": location_roles,
            "places": places,
            "corridors": corridors,
            "mobility_signals": mobility_signals,
            "latest_state": state,
            "recent_moods": recent_moods,
        }
    )


@api_bp.post("/capture")
def capture() -> tuple[Response, int] | Response:
    payload = request.get_json(silent=True) or {}
    raw_text = str(payload.get("text") or payload.get("content") or "").strip()
    if not raw_text:
        return jsonify({"error": "Text is required."}), 400

    parsed = parse_capture(raw_text)
    conn = get_db()

    item_type = str(payload.get("item_type") or parsed["item_type"]).lower()
    if item_type not in VALID_ITEM_TYPES:
        item_type = parsed["item_type"]

    # Resolve optional workflow hint (+wf:slug)
    workflow_id: int | None = None
    if parsed["workflow_hint"]:
        slug = parsed["workflow_hint"].replace("_", " ").replace("-", " ")
        wf_row = conn.execute(
            "SELECT id FROM workflows WHERE lower(name) LIKE ? OR lower(name) LIKE ? ORDER BY id DESC LIMIT 1",
            (f"%{parsed['workflow_hint']}%", f"%{slug}%"),
        ).fetchone()
        if wf_row:
            workflow_id = int(wf_row["id"])

    # Resolve optional task_class from @location_role hint if unambiguous
    task_class_id: int | None = None
    if parsed["location_role_hints"]:
        role_code = parsed["location_role_hints"][0]
        tc_rows = conn.execute(
            """
            SELECT DISTINCT tc.id
            FROM task_classes tc
            LEFT JOIN task_class_location_roles tclr ON tclr.task_class_id = tc.id
            LEFT JOIN location_roles lr ON lr.id = tclr.location_role_id
            WHERE lower(tc.code) = ? OR lower(lr.code) = ?
            """,
            (role_code, role_code),
        ).fetchall()
        if len(tc_rows) == 1:
            task_class_id = int(tc_rows[0]["id"])

    source = "nlp_capture" if parsed["tokens_found"] else "manual"
    cur = conn.execute(
        """
        INSERT INTO items (
            item_type, title, content, status, priority,
            task_class_id, workflow_id, est_duration_min, source
        ) VALUES (?, ?, ?, 'inbox', ?, ?, ?, ?, ?)
        """,
        (
            item_type,
            parsed["title"],
            parsed["content"],
            parsed["priority"],
            task_class_id,
            workflow_id,
            parsed["est_duration_min"],
            source,
        ),
    )
    item_id = int(cur.lastrowid)

    # Link parsed tags + any explicit tags array in payload
    for tag_info in parsed["tags"]:
        tid = _get_or_create_tag(conn, tag_info["name"], tag_info["facet"])
        conn.execute(
            "INSERT OR IGNORE INTO item_tags (item_id, tag_id, confidence, source) VALUES (?, ?, ?, ?)",
            (item_id, tid, 1.0, source),
        )

    for extra in payload.get("tags") or []:
        if isinstance(extra, str) and extra.strip():
            raw = extra.strip()
            facet, name = ("topic", raw)
            if ":" in raw:
                f_part, n_part = raw.split(":", 1)
                facet, name = f_part.strip().lower(), n_part.strip().lower()
            tid = _get_or_create_tag(conn, name, facet)
            conn.execute(
                "INSERT OR IGNORE INTO item_tags (item_id, tag_id, confidence, source) VALUES (?, ?, 1.0, 'manual')",
                (item_id, tid),
            )

    conn.commit()
    item = _fetch_item_detail(conn, item_id)
    return jsonify({"item": item, "parsed": parsed}), 201


@api_bp.get("/items")
def list_items() -> Response:
    conn = get_db()
    wf_raw = request.args.get("workflow_id")
    workflow_id = int(wf_raw) if wf_raw and wf_raw.isdigit() else None
    items = _query_items(
        conn,
        status=request.args.get("status"),
        item_type=request.args.get("item_type"),
        workflow_id=workflow_id,
        tags_param=request.args.get("tags"),
        search_q=request.args.get("q"),
    )
    return jsonify({"items": items, "count": len(items)})


@api_bp.get("/items/<int:item_id>")
def get_item(item_id: int) -> tuple[Response, int] | Response:
    conn = get_db()
    item = _fetch_item_detail(conn, item_id)
    if not item:
        return jsonify({"error": "Item not found."}), 404
    return jsonify({"item": item})


@api_bp.patch("/items/<int:item_id>")
def update_item(item_id: int) -> tuple[Response, int] | Response:
    conn = get_db()
    existing = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if not existing:
        return jsonify({"error": "Item not found."}), 404

    payload = request.get_json(silent=True) or {}
    allowed_fields = {
        "item_type",
        "title",
        "content",
        "status",
        "priority",
        "task_class_id",
        "workflow_id",
        "est_duration_min",
        "actual_duration_min",
        "min_energy",
        "preferred_mood",
        "due_at",
        "sched_start_at",
        "sched_end_at",
        "default_visibility",
    }

    updates: list[str] = []
    params: list[Any] = []

    for field in allowed_fields:
        if field not in payload:
            continue
        val = payload[field]
        if val == "":
            val = None
        if field == "item_type" and val not in VALID_ITEM_TYPES:
            return jsonify({"error": f"Invalid item_type: {val}"}), 400
        if field == "status" and val not in VALID_STATUSES:
            return jsonify({"error": f"Invalid status: {val}"}), 400
        if field == "default_visibility" and val not in VALID_VISIBILITIES:
            return jsonify({"error": f"Invalid default_visibility: {val}"}), 400
        if field in {"priority", "min_energy"} and val is not None:
            val = int(val)
            if not (1 <= val <= 5):
                return jsonify({"error": f"{field} must be between 1 and 5."}), 400
        if field == "est_duration_min" and val is not None:
            val = int(val)
            if val <= 0:
                return jsonify({"error": "est_duration_min must be positive."}), 400
        if field in {"task_class_id", "workflow_id"} and val is not None:
            val = int(val)

        updates.append(f"{field} = ?")
        params.append(val)

        if field == "status":
            if val == "completed":
                updates.append("completed_at = CURRENT_TIMESTAMP")
            elif existing["status"] == "completed":
                updates.append("completed_at = NULL")

    if updates:
        params.append(item_id)
        conn.execute(f"UPDATE items SET {', '.join(updates)} WHERE id = ?", params)

    if "tag_ids" in payload and isinstance(payload["tag_ids"], list):
        conn.execute("DELETE FROM item_tags WHERE item_id = ?", (item_id,))
        for raw_tid in payload["tag_ids"]:
            conn.execute(
                "INSERT OR IGNORE INTO item_tags (item_id, tag_id, confidence, source) VALUES (?, ?, 1.0, 'manual')",
                (item_id, int(raw_tid)),
            )

    conn.commit()
    return jsonify({"item": _fetch_item_detail(conn, item_id)})


@api_bp.delete("/items/<int:item_id>")
def delete_item(item_id: int) -> tuple[Response, int] | Response:
    conn = get_db()
    cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Item not found."}), 404
    return jsonify({"status": "deleted", "id": item_id})


@api_bp.post("/items/<int:item_id>/dependencies")
def add_dependency(item_id: int) -> tuple[Response, int] | Response:
    payload = request.get_json(silent=True) or {}
    prior_raw = payload.get("prior_item_id")
    if prior_raw is None:
        return jsonify({"error": "prior_item_id is required."}), 400
    prior_item_id = int(prior_raw)
    dep_type = str(payload.get("dependency_type") or "finish_to_start")
    if dep_type not in VALID_DEPENDENCY_TYPES:
        return jsonify({"error": f"Invalid dependency_type: {dep_type}"}), 400

    conn = get_db()
    for check_id in (item_id, prior_item_id):
        if not conn.execute("SELECT 1 FROM items WHERE id = ?", (check_id,)).fetchone():
            return jsonify({"error": f"Item {check_id} not found."}), 404

    if would_create_cycle(conn, item_id, prior_item_id):
        return jsonify({"error": "Dependency rejected: would create a cycle (INV-TIM-01)."}), 400

    wf_row = conn.execute("SELECT workflow_id FROM items WHERE id = ?", (item_id,)).fetchone()
    conn.execute(
        """
        INSERT OR REPLACE INTO item_dependencies (item_id, prior_item_id, workflow_id, dependency_type)
        VALUES (?, ?, ?, ?)
        """,
        (item_id, prior_item_id, wf_row["workflow_id"] if wf_row else None, dep_type),
    )
    conn.commit()
    return jsonify({"item": _fetch_item_detail(conn, item_id)}), 201


@api_bp.delete("/items/<int:item_id>/dependencies/<int:prior_id>")
def remove_dependency(item_id: int, prior_id: int) -> Response:
    conn = get_db()
    conn.execute(
        "DELETE FROM item_dependencies WHERE item_id = ? AND prior_item_id = ?",
        (item_id, prior_id),
    )
    conn.commit()
    return jsonify({"status": "deleted", "item_id": item_id, "prior_item_id": prior_id})


@api_bp.get("/tags")
def list_tags() -> Response:
    conn = get_db()
    rows = conn.execute(
        """
        SELECT t.*, COUNT(it.item_id) AS item_count
        FROM tags t
        LEFT JOIN item_tags it ON it.tag_id = t.id
        GROUP BY t.id
        ORDER BY t.facet, COALESCE(t.parent_id, 0), t.name
        """
    ).fetchall()
    return jsonify({"tags": [dict(r) for r in rows]})


@api_bp.post("/tags")
def create_tag() -> tuple[Response, int] | Response:
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name") or "").strip().lower()
    if not name:
        return jsonify({"error": "Tag name is required."}), 400
    facet = str(payload.get("facet") or "topic").strip().lower()
    if facet not in VALID_FACETS:
        return jsonify({"error": f"Invalid facet: {facet}"}), 400
    parent_id = payload.get("parent_id")
    parent_id = int(parent_id) if parent_id not in (None, "") else None
    description = str(payload.get("description") or "").strip() or None
    color = str(payload.get("color") or "").strip() or None
    is_shared = 1 if payload.get("is_shared") else 0

    conn = get_db()
    try:
        cur = conn.execute(
            """
            INSERT INTO tags (name, facet, parent_id, description, color, is_shared)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, facet, parent_id, description, color, is_shared),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": f"Tag '{facet}:{name}' already exists."}), 409

    row = conn.execute("SELECT *, 0 AS item_count FROM tags WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify({"tag": dict(row)}), 201


@api_bp.post("/moods")
def create_mood() -> tuple[Response, int] | Response:
    payload = request.get_json(silent=True) or {}
    mood = str(payload.get("mood") or "").strip().lower()
    if not mood:
        return jsonify({"error": "mood is required."}), 400
    intensity = int(payload.get("intensity", 5))
    energy = payload.get("energy_level")
    energy = int(energy) if energy not in (None, "") else None
    focus = payload.get("focus_level")
    focus = int(focus) if focus not in (None, "") else None
    notes = str(payload.get("notes") or "").strip() or None

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO moods (mood, intensity, energy_level, focus_level, notes) VALUES (?, ?, ?, ?, ?)",
        (mood, intensity, energy, focus, notes),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM moods WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify({"mood": dict(row)}), 201


@api_bp.post("/state")
def update_state() -> tuple[Response, int] | Response:
    payload = request.get_json(silent=True) or {}
    conn = get_db()

    mood_id: int | None = None
    mood_label = str(payload.get("mood") or "").strip().lower()
    if mood_label:
        intensity = int(payload.get("intensity", 6))
        energy = payload.get("energy_level")
        energy = int(energy) if energy not in (None, "") else 3
        focus = payload.get("focus_level")
        focus = int(focus) if focus not in (None, "") else energy
        cur_m = conn.execute(
            "INSERT INTO moods (mood, intensity, energy_level, focus_level, notes) VALUES (?, ?, ?, ?, ?)",
            (mood_label, max(1, min(10, intensity)), max(1, min(5, energy)), max(1, min(5, focus)), payload.get("notes")),
        )
        mood_id = int(cur_m.lastrowid)
    elif payload.get("mood_id"):
        mood_id = int(payload["mood_id"])

    role_id: int | None = None
    if payload.get("location_role_id"):
        role_id = int(payload["location_role_id"])
    elif payload.get("location_role_code"):
        rr = conn.execute(
            "SELECT id FROM location_roles WHERE code = ?",
            (str(payload["location_role_code"]).strip().lower(),),
        ).fetchone()
        if rr:
            role_id = int(rr["id"])

    avail_raw = payload.get("available_minutes")
    avail = int(avail_raw) if avail_raw not in (None, "") else None
    travel_mode = str(payload.get("travel_mode") or "").strip().lower() or None
    if travel_mode and travel_mode not in VALID_TRAVEL_MODES:
        return jsonify({"error": f"Invalid travel_mode: {travel_mode}"}), 400
    corridor_id = int(payload["active_corridor_id"]) if payload.get("active_corridor_id") else None
    active_tags = payload.get("active_tag_ids")

    conn.execute(
        """
        INSERT INTO state_snapshots (
            current_location_role_id, active_corridor_id, available_minutes,
            travel_mode, mood_id, active_tag_ids_json, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            role_id,
            corridor_id,
            avail,
            travel_mode,
            mood_id,
            json.dumps(active_tags) if isinstance(active_tags, list) else None,
            payload.get("notes"),
        ),
    )
    conn.commit()
    state, eligible, blocked = _compute_now_shortlist(conn)
    return jsonify({"latest_state": state, "eligible_tasks": eligible, "blocked_tasks": blocked}), 201


@api_bp.get("/now")
def now_shortlist() -> Response:
    conn = get_db()
    state, eligible, blocked = _compute_now_shortlist(conn, tags_param=request.args.get("tags"))
    return jsonify({"latest_state": state, "eligible_tasks": eligible, "blocked_tasks": blocked})


@api_bp.post("/workflows/instantiate")
def instantiate_workflow() -> tuple[Response, int] | Response:
    payload = request.get_json(silent=True) or {}
    tpl_id = int(payload.get("template_id") or 0)
    if tpl_id <= 0:
        return jsonify({"error": "template_id is required."}), 400

    conn = get_db()
    tpl = conn.execute("SELECT * FROM workflow_templates WHERE id = ?", (tpl_id,)).fetchone()
    if not tpl:
        return jsonify({"error": "Workflow template not found."}), 404

    steps = conn.execute(
        "SELECT * FROM workflow_template_steps WHERE template_id = ? ORDER BY relative_day_offset, id",
        (tpl_id,),
    ).fetchall()
    if not steps:
        return jsonify({"error": "Template has no steps."}), 400

    start_str = payload.get("start_date") or date.today().isoformat()
    start_dt = date.fromisoformat(start_str)
    offsets = [int(s["relative_day_offset"] or 0) for s in steps]
    wf_start = (start_dt + timedelta(days=min(offsets))).isoformat()
    wf_end = (start_dt + timedelta(days=max(offsets))).isoformat()
    wf_name = str(payload.get("name") or f"{tpl['name']} ({wf_start})").strip()
    plan_id = int(payload["plan_id"]) if payload.get("plan_id") else None

    cur_wf = conn.execute(
        """
        INSERT INTO workflows (plan_id, template_id, name, description, start_date, end_date, status)
        VALUES (?, ?, ?, ?, ?, ?, 'active')
        """,
        (plan_id, tpl_id, wf_name, tpl["description"], wf_start, wf_end),
    )
    wf_id = int(cur_wf.lastrowid)

    key_to_item: dict[str, int] = {}
    prior_keys_used: set[str] = set()
    for step in steps:
        due_day = (start_dt + timedelta(days=int(step["relative_day_offset"] or 0))).isoformat()
        cur_item = conn.execute(
            """
            INSERT INTO items (
                item_type, title, content, status, priority, task_class_id,
                workflow_id, est_duration_min, due_at, source
            ) VALUES (?, ?, ?, 'active', 2, ?, ?, ?, ?, 'workflow_template')
            """,
            (
                step["item_type"],
                step["title"],
                f"Instantiated from template '{tpl['name']}' step '{step['step_key']}'.",
                step["task_class_id"],
                wf_id,
                step["est_duration_min"],
                f"{due_day} 17:00:00",
            ),
        )
        key_to_item[step["step_key"]] = int(cur_item.lastrowid)
        if step["prior_step_key"]:
            prior_keys_used.add(step["prior_step_key"])

    for step in steps:
        prior_key = step["prior_step_key"]
        if prior_key and prior_key in key_to_item:
            conn.execute(
                """
                INSERT INTO item_dependencies (item_id, prior_item_id, workflow_id, dependency_type)
                VALUES (?, ?, ?, ?)
                """,
                (
                    key_to_item[step["step_key"]],
                    key_to_item[prior_key],
                    wf_id,
                    step["dependency_type"],
                ),
            )

    terminal_keys = [s["step_key"] for s in steps if s["step_key"] not in prior_keys_used]
    if terminal_keys:
        conn.execute(
            "UPDATE workflows SET terminal_item_id = ? WHERE id = ?",
            (key_to_item[terminal_keys[-1]], wf_id),
        )

    conn.commit()
    wf_row = conn.execute("SELECT * FROM workflows WHERE id = ?", (wf_id,)).fetchone()
    return jsonify({"workflow": dict(wf_row), "created_item_ids": list(key_to_item.values())}), 201


@api_bp.get("/export")
def export_json() -> Response:
    conn = get_db()
    snapshot = export_snapshot(conn)
    snapshot["exported_at"] = datetime.now(timezone.utc).isoformat()
    payload = json.dumps(snapshot, indent=2)
    return Response(
        payload,
        mimetype="application/json",
        headers={"Content-Disposition": 'attachment; filename="meowdybrain_export.json"'},
    )


@api_bp.post("/demo/reset")
def demo_reset() -> tuple[Response, int] | Response:
    if not current_app.config["PREVIEW_MODE"]:
        return jsonify({"error": "Demo reset is only enabled in preview mode."}), 403
    close_db()
    reset_demo_db(current_app.config["DB_PATH"])
    return jsonify({"status": "reset", "message": "Demo database restored."})
