# Unified Data Model (SQLite 3)

The unified v1 schema lives in [`schema/unified_schema.sql`](https://github.com/ProfSteve/meowdy_brain/blob/main/schema/unified_schema.sql) with an executable sample dataset in [`schema/seed_example.sql`](https://github.com/ProfSteve/meowdy_brain/blob/main/schema/seed_example.sql).

It implements the full 5-domain ontology in **local-first SQLite 3** with `PRAGMA foreign_keys = ON`, WAL journaling, strict `CHECK` constraints, FTS5 full-text search, and SQL views implementing the dissertation's processing operators.

## Domain ER Diagrams

### 1. Knowledge & Task Information Management (KB + TIM)

```mermaid
erDiagram
    plans ||--o{ workflows : "groups"
    workflow_templates ||--o{ workflow_template_steps : "defines"
    workflow_templates ||--o{ workflows : "instantiates"
    workflows ||--o{ items : "contains"
    items ||--o{ item_dependencies : "depends on (item_id)"
    items ||--o{ item_dependencies : "enables (prior_item_id)"
    items ||--o{ item_tags : "tagged with"
    tags ||--o{ item_tags : "applied to"
    tags ||--o{ tags : "parent_id (Tag Tree)"
```

### 2. Location Information Management & Mobility (LIM)

```mermaid
erDiagram
    task_classes ||--o{ items : "classifies"
    task_classes ||--o{ task_class_location_roles : "maps"
    location_roles ||--o{ task_class_location_roles : "fulfills"
    location_roles ||--o{ place_roles : "assigned to"
    places ||--o{ place_roles : "serves"
    location_roles ||--o{ user_place_roles : "private role"
    places |o--o{ user_place_roles : "optional shared building"
    places |o--o{ corridors : "public anchor"
    user_place_roles |o--o{ corridors : "private anchor"
```

### 3. State Information Management & Privacy (SIM + PRIV)

```mermaid
erDiagram
    moods ||--o{ state_snapshots : "mood_id"
    location_roles ||--o{ state_snapshots : "current role"
    corridors ||--o{ state_snapshots : "active corridor"
    circles ||--o{ circle_members : "contains"
    contacts ||--o{ circle_members : "member of"
    circles ||--o{ disclosure_policies : "governed by"
    disclosure_policies ||--o{ disclosure_log : "enforces"
    items |o--o{ disclosure_log : "disclosed item"
```

## Evolution From v0 (`schema.sql`) to v1 (`unified_schema.sql`)

| v0 Prototype Table | v1 Unified Equivalent | Compatibility & Upgrade Path |
| --- | --- | --- |
| `notes` (`id`, `content`, `created_at`) | `items` (`item_type = 'note'`) | Exposed transparently via `v_legacy_notes`. Existing rows copy cleanly with `item_type = 'note'`, `status = 'inbox'`. |
| `tags` (`id`, `name`, `description`) | `tags` (+ `facet`, `parent_id`, `color`, `is_shared`) | Existing rows default to `facet = 'topic'`, `parent_id = NULL`, `is_shared = 0`. |
| `note_tags` (`note_id`, `tag_id`) | `item_tags` (`item_id`, `tag_id`, `confidence`, `source`) | Direct 1:1 mapping preserving strict `AND` intersection queries. |
| `moods` (`id`, `mood`, `intensity`, `notes`, `timestamp`) | `moods` (+ `energy_level`, `focus_level`) | Fully backward compatible; new columns are nullable. |

## Pages in This Section

- [Table Reference](table-reference.md) — Exact column, constraint, FK, trigger, and index specification for every table.
- [Views & Operators](views-and-operators.md) — Mapping Dissertation Table 6-1 operators to SQL views and copy-paste queries.
