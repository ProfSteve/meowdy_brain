# Table Reference

Every table below matches [`schema/unified_schema.sql`](https://github.com/ProfSteve/meowdy_brain/blob/main/schema/unified_schema.sql) verbatim.

## 1. Location Information Management (LIM)

### `task_classes`
Functional activity archetypes translating `items` to `location_roles`.

| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | |
| `code` | `TEXT` | `NOT NULL UNIQUE` | e.g., `reading`, `grocery`, `lab_prep` |
| `name` | `TEXT` | `NOT NULL` | Display label |
| `description` | `TEXT` | nullable | |
| `default_duration_min` | `INTEGER` | `CHECK (> 0)` | Optional default duration estimate |
| `typical_energy` | `INTEGER` | `CHECK (BETWEEN 1 AND 5)` | Optional baseline energy |

### `location_roles`
Capability abstractions (e.g., `quiet_study`, `grocery`, `civic_plaza`, `home`, `work`).

| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | |
| `code` | `TEXT` | `NOT NULL UNIQUE` | Stable role code |
| `name` | `TEXT` | `NOT NULL` | Display label |
| `description` | `TEXT` | nullable | |
| `is_civic_shareable` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK IN (0,1)` | `0` for `home`/`work` |

### `task_class_location_roles`
Weighted join between `task_classes` and `location_roles`.

| Column | Type | Constraints |
| --- | --- | --- |
| `task_class_id` | `INTEGER` | `PK, FK -> task_classes(id) ON DELETE CASCADE` |
| `location_role_id` | `INTEGER` | `PK, FK -> location_roles(id) ON DELETE CASCADE` |
| `suitability_score` | `INTEGER` | `NOT NULL DEFAULT 3 CHECK (BETWEEN 1 AND 5)` |
| `notes` | `TEXT` | nullable |

### `places`
Strictly public/civic physical locations (`INV-LIM-01`).

| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | |
| `name` | `TEXT` | `NOT NULL` | |
| `address`, `city`, `state`, `postal_code` | `TEXT` | nullable | Civic street metadata |
| `latitude` | `REAL` | `CHECK (-90..90)` | Public venue coordinate |
| `longitude` | `REAL` | `CHECK (-180..180)` | Public venue coordinate |
| `plus_code` | `TEXT` | nullable | Open Location Code (aligned with `meowdy_place`) |
| `grid_cell_id` | `TEXT` | nullable | 300m × 300m civic cell identifier |
| `census_tlid` | `TEXT` | nullable | Dissertation Census TIGER/Line block ID |
| `catalog_source`, `external_ref` | `TEXT` | nullable | Links to `meowdy_catalog` / `meowdy_place` |
| `is_public` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (is_public = 1)` | Enforces public-only rule at DDL level |
| `created_at`, `updated_at` | `DATETIME` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | Auto-updated via trigger |

### `place_roles`
Many-to-many role assignments for public places (`place_id`, `location_role_id`, `source`, `confidence`).

### `user_place_roles`
Privacy-isolated personal anchors (Dissertation: `UserLocationClass`).

| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | |
| `alias_label` | `TEXT` | `NOT NULL` | e.g., `Home Apartment`, `Campus Office` |
| `location_role_id` | `INTEGER` | `NOT NULL, FK -> location_roles(id) ON DELETE RESTRICT` | |
| `sensitivity_tier` | `TEXT` | `NOT NULL CHECK IN (...)` | `home_private_permanent`, `work_semi_public_semi_permanent`, `social_public_temporary` |
| `place_id` | `INTEGER` | `FK -> places(id) ON DELETE SET NULL` | Optional shared building link |
| `private_address` | `TEXT` | nullable | Never exposed by `v_safe_disclosures` |
| `private_latitude`, `private_longitude` | `REAL` | range checked | Never exposed by `v_safe_disclosures` |
| `grid_cell_id` | `TEXT` | nullable | Coarse 300m cell |
| `never_share_exact` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK IN (0,1)` | Hard privacy guard |
| `created_at` | `DATETIME` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | |

### `corridors`
Time-bounded travel segments connecting public or private anchors via coarse 300m grid cells (`id`, `name`, `origin_user_place_id`, `origin_place_id`, `dest_user_place_id`, `dest_place_id`, `departure_at`, `arrival_at`, `travel_mode`, `grid_cells_json`, `est_travel_min`, `est_cost_cents`).

### `mobility_signals`
Cached read-only snapshots from `meowdy_catalog`, `meowdy_place`, `gbfs`, `gtfs`, or `weather` (`id`, `source_system`, `grid_cell_id`, `signal_type`, `payload_json`, `observed_at`, `expires_at`).

---

## 2. Task Information Management (TIM)

### `plans`
Activity-level goal containers (`id`, `name`, `description`, `horizon_start`, `horizon_end`, `status`, `target_completion_rate` default `0.75`, `review_cadence_days` default `30`, `created_at`, `updated_at`).

### `workflow_templates` & `workflow_template_steps`
Reusable, place-agnostic blueprints (`workflow_templates`: `id`, `name`, `description`, `recurrence_rule`, `is_shareable`, `created_at`; `workflow_template_steps`: `id`, `template_id`, `step_key`, `title`, `item_type`, `task_class_id`, `est_duration_min`, `prior_step_key`, `dependency_type`, `relative_day_offset`).

### `workflows`
Concrete workflow instances (`id`, `plan_id`, `template_id`, `name`, `description`, `start_date`, `end_date`, `terminal_item_id`, `status`, `created_at`, `updated_at`).

---

## 3. Knowledge & Unified Items (KB)

### `items`
Single unified table capturing `note`, `task`, and `event` records.

| Group | Columns |
| --- | --- |
| Identity | `id`, `item_type` (`note`/`task`/`event`), `title`, `content`, `source` (`manual`/`nlp_capture`/`calendar_sync`/`workflow_template`) |
| Lifecycle | `status` (`inbox`/`active`/`scheduled`/`in_progress`/`completed`/`deferred`/`abandoned`), `priority` (`1..5`), `created_at`, `updated_at`, `completed_at` |
| TIM links | `task_class_id` (FK), `workflow_id` (FK) |
| Time | `est_duration_min`, `actual_duration_min`, `sched_start_at`, `sched_end_at`, `window_start_at`, `window_end_at`, `due_at`, `recurrence_rule` |
| SIM hints | `min_energy` (`1..5`), `preferred_mood` |
| Privacy | `privacy_domain` (`physical`/`location`/`informational`/`organizational`), `default_visibility` (`private`/`circle`/`plaza_ephemeral`) |

### `item_dependencies`
DAG edge table (`item_id`, `prior_item_id`, `workflow_id`, `dependency_type` in `finish_to_start` / `start_to_start` / `soft_prefers`; `CHECK (item_id != prior_item_id)`).

### `tags` & `item_tags`
- `tags`: `id`, `name`, `facet` (`topic`/`location_role`/`task_class`/`mood`/`workflow`/`privacy_scope`/`civic`), `parent_id` (self-FK), `description`, `color`, `is_shared`, `created_at`; `UNIQUE(facet, name)`.
- `item_tags`: `item_id`, `tag_id`, `confidence` (`0.0..1.0`), `source`, `created_at`.

---

## 4. State Information Management (SIM)

- **`moods`**: `id`, `mood`, `intensity` (`1..10`), `energy_level` (`1..5`), `focus_level` (`1..5`), `notes`, `timestamp`.
- **`state_snapshots`**: `id`, `captured_at`, `current_location_role_id`, `current_grid_cell_id`, `active_corridor_id`, `available_minutes`, `travel_mode`, `mood_id`, `active_tag_ids_json`, `notes`.

---

## 5. Social Trust, Privacy & Audit (PRIV)

- **`circles`**: `id`, `name` (`UNIQUE`), `description`, `trust_tier` (`self`/`intimate`/`trusted`/`peer`/`civic_plaza`), `default_max_granularity`, `created_at`.
- **`contacts`**: `id`, `display_name`, `handle`, `relationship_symmetry`, `tie_duration`, `prior_knowledge`, `created_at`.
- **`circle_members`**: `circle_id`, `contact_id`, `added_at`.
- **`disclosure_policies`**: `id`, `name`, `circle_id`, `privacy_domain`, `max_spatial_granularity`, `share_activity_instead_of_location`, `ttl_minutes`, `allow_reshare`, `enabled`.
- **`disclosure_log`**: `id`, `item_id`, `policy_id`, `target_channel`, `emitted_granularity`, `emitted_payload_summary`, `emitted_at`, `expires_at`, `revoked_at`.

---

## Full-Text Search, Triggers & Indexes

- **`items_fts`**: SQLite FTS5 external-content virtual table indexing `items(title, content)` kept in sync via `trg_items_ai`, `trg_items_ad`, and `trg_items_au`.
- **`updated_at` triggers**: `trg_items_updated_at`, `trg_plans_updated_at`, `trg_workflows_updated_at`, `trg_places_updated_at`.
- **Indexes**: 18 targeted B-tree indexes covering type/status, workflows, task classes, schedules, deadlines, DAG reverse lookups, tag hierarchy, 300m grid cells, mobility signals, mood/state timestamps, and disclosure audit lookups.
