-- =============================================================================
-- Meowdy Brain — Unified SQLite 3 Data Model (v1.0)
-- Ontology alignment: ontology/meowdy_brain.yaml (namespace mb:)
--
-- Design pillars:
--   1. Unified Knowledge & Items (KB): progressive structuring note -> task -> event
--   2. Task Information Management (TIM): Plans, Workflow Templates/Instances, DAG
--   3. Location Information Management (LIM): TaskClass <-> LocationRole <-> Place
--      plus privacy-isolated UserPlaceRole and coarse 300m Corridors
--   4. State Information Management (SIM): Moods, energy/focus, runtime StateSnapshots
--   5. Social Trust & Privacy: Circles, Contacts, DisclosurePolicies, DisclosureLog
--
-- Backward compatibility:
--   Preserves legacy v0 prototype shape via v_legacy_notes (notes, tags, moods).
--   Legacy v0 file schema.sql remains untouched on main.
-- =============================================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- =============================================================================
-- 1. Location Information Management (LIM) Core Tables
--    (Defined early because items and workflows reference task_classes.)
-- =============================================================================

CREATE TABLE IF NOT EXISTS task_classes (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    code                 TEXT    NOT NULL UNIQUE,
    name                 TEXT    NOT NULL,
    description          TEXT,
    default_duration_min INTEGER CHECK (default_duration_min IS NULL OR default_duration_min > 0),
    typical_energy       INTEGER CHECK (typical_energy IS NULL OR typical_energy BETWEEN 1 AND 5)
);

CREATE TABLE IF NOT EXISTS location_roles (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    code               TEXT    NOT NULL UNIQUE,
    name               TEXT    NOT NULL,
    description        TEXT,
    is_civic_shareable INTEGER NOT NULL DEFAULT 1 CHECK (is_civic_shareable IN (0, 1))
);

CREATE TABLE IF NOT EXISTS task_class_location_roles (
    task_class_id     INTEGER NOT NULL,
    location_role_id  INTEGER NOT NULL,
    suitability_score INTEGER NOT NULL DEFAULT 3 CHECK (suitability_score BETWEEN 1 AND 5),
    notes             TEXT,
    PRIMARY KEY (task_class_id, location_role_id),
    FOREIGN KEY (task_class_id)    REFERENCES task_classes(id)    ON DELETE CASCADE,
    FOREIGN KEY (location_role_id) REFERENCES location_roles(id)  ON DELETE CASCADE
);

-- Public / civic physical locations ONLY (INV-LIM-01).
-- Personal residences and private routines belong strictly in user_place_roles.
CREATE TABLE IF NOT EXISTS places (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    address        TEXT,
    city           TEXT,
    state          TEXT,
    postal_code    TEXT,
    latitude       REAL    CHECK (latitude  IS NULL OR latitude  BETWEEN -90.0  AND 90.0),
    longitude      REAL    CHECK (longitude IS NULL OR longitude BETWEEN -180.0 AND 180.0),
    plus_code      TEXT,
    grid_cell_id   TEXT,
    census_tlid    TEXT,
    catalog_source TEXT,
    external_ref   TEXT,
    is_public      INTEGER NOT NULL DEFAULT 1 CHECK (is_public = 1),
    created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS place_roles (
    place_id         INTEGER NOT NULL,
    location_role_id INTEGER NOT NULL,
    source           TEXT    NOT NULL DEFAULT 'manual',
    confidence       REAL    NOT NULL DEFAULT 1.0 CHECK (confidence BETWEEN 0.0 AND 1.0),
    PRIMARY KEY (place_id, location_role_id),
    FOREIGN KEY (place_id)         REFERENCES places(id)         ON DELETE CASCADE,
    FOREIGN KEY (location_role_id) REFERENCES location_roles(id) ON DELETE CASCADE
);

-- Privacy-isolated personal place bindings (Dissertation: UserLocationClass).
-- Supports referencing a shared public building (place_id) while keeping the
-- personal role (e.g., home) and private coordinates strictly isolated.
CREATE TABLE IF NOT EXISTS user_place_roles (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    alias_label       TEXT    NOT NULL,
    location_role_id  INTEGER NOT NULL,
    sensitivity_tier  TEXT    NOT NULL CHECK (sensitivity_tier IN (
                          'home_private_permanent',
                          'work_semi_public_semi_permanent',
                          'social_public_temporary'
                      )),
    place_id          INTEGER,
    private_address   TEXT,
    private_latitude  REAL    CHECK (private_latitude  IS NULL OR private_latitude  BETWEEN -90.0  AND 90.0),
    private_longitude REAL    CHECK (private_longitude IS NULL OR private_longitude BETWEEN -180.0 AND 180.0),
    grid_cell_id      TEXT,
    never_share_exact INTEGER NOT NULL DEFAULT 1 CHECK (never_share_exact IN (0, 1)),
    created_at        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (location_role_id) REFERENCES location_roles(id) ON DELETE RESTRICT,
    FOREIGN KEY (place_id)         REFERENCES places(id)         ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS corridors (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    name                 TEXT    NOT NULL,
    origin_user_place_id INTEGER,
    origin_place_id      INTEGER,
    dest_user_place_id   INTEGER,
    dest_place_id        INTEGER,
    departure_at         DATETIME,
    arrival_at           DATETIME,
    travel_mode          TEXT    NOT NULL DEFAULT 'transit' CHECK (travel_mode IN (
                             'walk', 'bike', 'scooter', 'transit', 'drive', 'carpool'
                         )),
    grid_cells_json      TEXT,
    est_travel_min       INTEGER CHECK (est_travel_min IS NULL OR est_travel_min >= 0),
    est_cost_cents       INTEGER CHECK (est_cost_cents IS NULL OR est_cost_cents >= 0),
    FOREIGN KEY (origin_user_place_id) REFERENCES user_place_roles(id) ON DELETE SET NULL,
    FOREIGN KEY (origin_place_id)      REFERENCES places(id)           ON DELETE SET NULL,
    FOREIGN KEY (dest_user_place_id)   REFERENCES user_place_roles(id) ON DELETE SET NULL,
    FOREIGN KEY (dest_place_id)        REFERENCES places(id)           ON DELETE SET NULL
);

-- Read-only cached external mobility & civic signals (meowdy_catalog / meowdy_place).
CREATE TABLE IF NOT EXISTS mobility_signals (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    source_system TEXT    NOT NULL CHECK (source_system IN (
                      'meowdy_catalog', 'meowdy_place', 'gbfs', 'gtfs', 'weather'
                  )),
    grid_cell_id  TEXT,
    signal_type   TEXT    NOT NULL,
    payload_json  TEXT    NOT NULL,
    observed_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at    DATETIME
);

-- =============================================================================
-- 2. Task Information Management (TIM) Core Tables
-- =============================================================================

CREATE TABLE IF NOT EXISTS plans (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    name                   TEXT    NOT NULL,
    description            TEXT,
    horizon_start          DATE,
    horizon_end            DATE,
    status                 TEXT    NOT NULL DEFAULT 'active' CHECK (status IN (
                               'active', 'paused', 'completed', 'abandoned'
                           )),
    target_completion_rate REAL    NOT NULL DEFAULT 0.75 CHECK (target_completion_rate BETWEEN 0.0 AND 1.0),
    review_cadence_days    INTEGER NOT NULL DEFAULT 30   CHECK (review_cadence_days > 0),
    created_at             DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at             DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Reusable, place-agnostic workflow blueprints (separating structure from instance).
CREATE TABLE IF NOT EXISTS workflow_templates (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    description     TEXT,
    recurrence_rule TEXT,
    is_shareable    INTEGER NOT NULL DEFAULT 0 CHECK (is_shareable IN (0, 1)),
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS workflow_template_steps (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    template_id      INTEGER NOT NULL,
    step_key         TEXT    NOT NULL,
    title            TEXT    NOT NULL,
    item_type        TEXT    NOT NULL DEFAULT 'task' CHECK (item_type IN ('note', 'task', 'event')),
    task_class_id    INTEGER,
    est_duration_min INTEGER CHECK (est_duration_min IS NULL OR est_duration_min > 0),
    prior_step_key   TEXT,
    dependency_type  TEXT    NOT NULL DEFAULT 'finish_to_start' CHECK (dependency_type IN (
                         'finish_to_start', 'start_to_start', 'soft_prefers'
                     )),
    relative_day_offset INTEGER DEFAULT 0,
    UNIQUE (template_id, step_key),
    FOREIGN KEY (template_id)   REFERENCES workflow_templates(id) ON DELETE CASCADE,
    FOREIGN KEY (task_class_id) REFERENCES task_classes(id)       ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS workflows (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id          INTEGER,
    template_id      INTEGER,
    name             TEXT    NOT NULL,
    description      TEXT,
    start_date       DATE,
    end_date         DATE,
    terminal_item_id INTEGER,
    status           TEXT    NOT NULL DEFAULT 'active' CHECK (status IN (
                         'planned', 'active', 'completed', 'slipped', 'abandoned'
                     )),
    created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (plan_id)     REFERENCES plans(id)              ON DELETE SET NULL,
    FOREIGN KEY (template_id) REFERENCES workflow_templates(id) ON DELETE SET NULL
    -- terminal_item_id is logically bound to items(id); kept unconstrained at DDL
    -- creation time to avoid circular FK bootstrap order on insert.
);

-- =============================================================================
-- 3. Knowledge & Unified Items (KB)
-- =============================================================================

-- Single unified table capturing Notes, Tasks, and Events (progressive structuring).
CREATE TABLE IF NOT EXISTS items (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    item_type           TEXT    NOT NULL DEFAULT 'note' CHECK (item_type IN ('note', 'task', 'event')),
    title               TEXT,
    content             TEXT    NOT NULL,
    status              TEXT    NOT NULL DEFAULT 'inbox' CHECK (status IN (
                            'inbox', 'active', 'scheduled', 'in_progress',
                            'completed', 'deferred', 'abandoned'
                        )),
    priority            INTEGER NOT NULL DEFAULT 3 CHECK (priority BETWEEN 1 AND 5),
    task_class_id       INTEGER,
    workflow_id         INTEGER,
    est_duration_min    INTEGER CHECK (est_duration_min IS NULL OR est_duration_min > 0),
    actual_duration_min INTEGER CHECK (actual_duration_min IS NULL OR actual_duration_min >= 0),
    sched_start_at      DATETIME,
    sched_end_at        DATETIME,
    window_start_at     DATETIME,
    window_end_at       DATETIME,
    due_at              DATETIME,
    recurrence_rule     TEXT,
    min_energy          INTEGER CHECK (min_energy IS NULL OR min_energy BETWEEN 1 AND 5),
    preferred_mood      TEXT,
    privacy_domain      TEXT    NOT NULL DEFAULT 'informational' CHECK (privacy_domain IN (
                            'physical', 'location', 'informational', 'organizational'
                        )),
    default_visibility  TEXT    NOT NULL DEFAULT 'private' CHECK (default_visibility IN (
                            'private', 'circle', 'plaza_ephemeral'
                        )),
    source              TEXT    NOT NULL DEFAULT 'manual' CHECK (source IN (
                            'manual', 'nlp_capture', 'calendar_sync', 'workflow_template'
                        )),
    created_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at        DATETIME,
    FOREIGN KEY (task_class_id) REFERENCES task_classes(id) ON DELETE SET NULL,
    FOREIGN KEY (workflow_id)   REFERENCES workflows(id)    ON DELETE SET NULL,
    CHECK (sched_end_at IS NULL OR sched_start_at IS NULL OR sched_end_at >= sched_start_at),
    CHECK (window_end_at IS NULL OR window_start_at IS NULL OR window_end_at >= window_start_at)
);

-- DAG edge table for task dependencies (Dissertation: TaskDependency).
-- Cycle prevention beyond self-loops is enforced by the application/TIM engine.
CREATE TABLE IF NOT EXISTS item_dependencies (
    item_id         INTEGER NOT NULL,
    prior_item_id   INTEGER NOT NULL,
    workflow_id     INTEGER,
    dependency_type TEXT    NOT NULL DEFAULT 'finish_to_start' CHECK (dependency_type IN (
                        'finish_to_start', 'start_to_start', 'soft_prefers'
                    )),
    PRIMARY KEY (item_id, prior_item_id),
    CHECK (item_id != prior_item_id),
    FOREIGN KEY (item_id)       REFERENCES items(id)     ON DELETE CASCADE,
    FOREIGN KEY (prior_item_id) REFERENCES items(id)     ON DELETE CASCADE,
    FOREIGN KEY (workflow_id)   REFERENCES workflows(id) ON DELETE SET NULL
);

-- Typed, hierarchical Tag Tree.
CREATE TABLE IF NOT EXISTS tags (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    facet       TEXT    NOT NULL DEFAULT 'topic' CHECK (facet IN (
                    'topic', 'location_role', 'task_class', 'mood',
                    'workflow', 'privacy_scope', 'civic'
                )),
    parent_id   INTEGER,
    description TEXT,
    color       TEXT,
    is_shared   INTEGER NOT NULL DEFAULT 0 CHECK (is_shared IN (0, 1)),
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (facet, name),
    FOREIGN KEY (parent_id) REFERENCES tags(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS item_tags (
    item_id    INTEGER NOT NULL,
    tag_id     INTEGER NOT NULL,
    confidence REAL    NOT NULL DEFAULT 1.0 CHECK (confidence BETWEEN 0.0 AND 1.0),
    source     TEXT    NOT NULL DEFAULT 'manual',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (item_id, tag_id),
    FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id)  REFERENCES tags(id)  ON DELETE CASCADE
);

-- =============================================================================
-- 4. State Information Management (SIM)
-- =============================================================================

CREATE TABLE IF NOT EXISTS moods (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    mood         TEXT    NOT NULL,
    intensity    INTEGER NOT NULL DEFAULT 5 CHECK (intensity BETWEEN 1 AND 10),
    energy_level INTEGER CHECK (energy_level IS NULL OR energy_level BETWEEN 1 AND 5),
    focus_level  INTEGER CHECK (focus_level  IS NULL OR focus_level  BETWEEN 1 AND 5),
    notes        TEXT,
    timestamp    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS state_snapshots (
    id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    captured_at              DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    current_location_role_id INTEGER,
    current_grid_cell_id     TEXT,
    active_corridor_id       INTEGER,
    available_minutes        INTEGER CHECK (available_minutes IS NULL OR available_minutes >= 0),
    travel_mode              TEXT CHECK (travel_mode IS NULL OR travel_mode IN (
                                 'walk', 'bike', 'scooter', 'transit', 'drive', 'carpool'
                             )),
    mood_id                  INTEGER,
    active_tag_ids_json      TEXT,
    notes                    TEXT,
    FOREIGN KEY (current_location_role_id) REFERENCES location_roles(id) ON DELETE SET NULL,
    FOREIGN KEY (active_corridor_id)       REFERENCES corridors(id)      ON DELETE SET NULL,
    FOREIGN KEY (mood_id)                  REFERENCES moods(id)          ON DELETE SET NULL
);

-- =============================================================================
-- 5. Social Trust, Privacy & Disclosure Auditing
-- =============================================================================

CREATE TABLE IF NOT EXISTS circles (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    name                    TEXT    NOT NULL UNIQUE,
    description             TEXT,
    trust_tier              TEXT    NOT NULL CHECK (trust_tier IN (
                                'self', 'intimate', 'trusted', 'peer', 'civic_plaza'
                            )),
    default_max_granularity TEXT    NOT NULL DEFAULT 'location_role' CHECK (default_max_granularity IN (
                                'none', 'location_role', 'corridor', 'grid_cell_300m', 'exact_coord'
                            )),
    created_at              DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS contacts (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name          TEXT    NOT NULL,
    handle                TEXT,
    relationship_symmetry TEXT    NOT NULL DEFAULT 'symmetric' CHECK (relationship_symmetry IN (
                              'symmetric', 'asymmetric_following', 'asymmetric_follower'
                          )),
    tie_duration          TEXT    NOT NULL DEFAULT 'short_term' CHECK (tie_duration IN (
                              'ephemeral', 'short_term', 'long_term'
                          )),
    prior_knowledge       TEXT    NOT NULL DEFAULT 'minimal' CHECK (prior_knowledge IN (
                              'none', 'minimal', 'established'
                          )),
    created_at            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS circle_members (
    circle_id  INTEGER NOT NULL,
    contact_id INTEGER NOT NULL,
    added_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (circle_id, contact_id),
    FOREIGN KEY (circle_id)  REFERENCES circles(id)  ON DELETE CASCADE,
    FOREIGN KEY (contact_id) REFERENCES contacts(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS disclosure_policies (
    id                                 INTEGER PRIMARY KEY AUTOINCREMENT,
    name                               TEXT    NOT NULL,
    circle_id                          INTEGER NOT NULL,
    privacy_domain                     TEXT    NOT NULL CHECK (privacy_domain IN (
                                           'physical', 'location', 'informational', 'organizational'
                                       )),
    max_spatial_granularity            TEXT    NOT NULL DEFAULT 'location_role' CHECK (max_spatial_granularity IN (
                                           'none', 'location_role', 'corridor', 'grid_cell_300m', 'exact_coord'
                                       )),
    share_activity_instead_of_location INTEGER NOT NULL DEFAULT 1 CHECK (share_activity_instead_of_location IN (0, 1)),
    ttl_minutes                        INTEGER CHECK (ttl_minutes IS NULL OR ttl_minutes > 0),
    allow_reshare                      INTEGER NOT NULL DEFAULT 0 CHECK (allow_reshare IN (0, 1)),
    enabled                            INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
    FOREIGN KEY (circle_id) REFERENCES circles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS disclosure_log (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id                 INTEGER,
    policy_id               INTEGER NOT NULL,
    target_channel          TEXT    NOT NULL,
    emitted_granularity     TEXT    NOT NULL CHECK (emitted_granularity IN (
                                'none', 'location_role', 'corridor', 'grid_cell_300m', 'exact_coord'
                            )),
    emitted_payload_summary TEXT,
    emitted_at              DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at              DATETIME,
    revoked_at              DATETIME,
    FOREIGN KEY (item_id)   REFERENCES items(id)               ON DELETE SET NULL,
    FOREIGN KEY (policy_id) REFERENCES disclosure_policies(id) ON DELETE RESTRICT
);

-- =============================================================================
-- 6. Indexes
-- =============================================================================

CREATE INDEX IF NOT EXISTS idx_items_type_status     ON items(item_type, status);
CREATE INDEX IF NOT EXISTS idx_items_workflow        ON items(workflow_id);
CREATE INDEX IF NOT EXISTS idx_items_task_class      ON items(task_class_id);
CREATE INDEX IF NOT EXISTS idx_items_sched_start     ON items(sched_start_at);
CREATE INDEX IF NOT EXISTS idx_items_due_at          ON items(due_at);
CREATE INDEX IF NOT EXISTS idx_deps_prior            ON item_dependencies(prior_item_id);
CREATE INDEX IF NOT EXISTS idx_workflows_plan        ON workflows(plan_id);
CREATE INDEX IF NOT EXISTS idx_tags_facet_name       ON tags(facet, name);
CREATE INDEX IF NOT EXISTS idx_tags_parent           ON tags(parent_id);
CREATE INDEX IF NOT EXISTS idx_item_tags_tag         ON item_tags(tag_id);
CREATE INDEX IF NOT EXISTS idx_places_grid_cell      ON places(grid_cell_id);
CREATE INDEX IF NOT EXISTS idx_user_places_grid_cell ON user_place_roles(grid_cell_id);
CREATE INDEX IF NOT EXISTS idx_user_places_role      ON user_place_roles(location_role_id);
CREATE INDEX IF NOT EXISTS idx_mobility_grid_cell    ON mobility_signals(grid_cell_id, signal_type);
CREATE INDEX IF NOT EXISTS idx_moods_timestamp       ON moods(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_state_captured        ON state_snapshots(captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_disclosure_log_item   ON disclosure_log(item_id);
CREATE INDEX IF NOT EXISTS idx_disclosure_log_policy ON disclosure_log(policy_id);

-- =============================================================================
-- 7. Full-Text Search (FTS5) & Sync Triggers
-- =============================================================================

CREATE VIRTUAL TABLE IF NOT EXISTS items_fts USING fts5(
    title,
    content,
    content='items',
    content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS trg_items_ai AFTER INSERT ON items BEGIN
    INSERT INTO items_fts(rowid, title, content) VALUES (new.id, new.title, new.content);
END;

CREATE TRIGGER IF NOT EXISTS trg_items_ad AFTER DELETE ON items BEGIN
    INSERT INTO items_fts(items_fts, rowid, title, content) VALUES ('delete', old.id, old.title, old.content);
END;

CREATE TRIGGER IF NOT EXISTS trg_items_au AFTER UPDATE ON items BEGIN
    INSERT INTO items_fts(items_fts, rowid, title, content) VALUES ('delete', old.id, old.title, old.content);
    INSERT INTO items_fts(rowid, title, content) VALUES (new.id, new.title, new.content);
END;

CREATE TRIGGER IF NOT EXISTS trg_items_updated_at AFTER UPDATE ON items
WHEN new.updated_at = old.updated_at
BEGIN
    UPDATE items SET updated_at = CURRENT_TIMESTAMP WHERE id = new.id;
END;

CREATE TRIGGER IF NOT EXISTS trg_plans_updated_at AFTER UPDATE ON plans
WHEN new.updated_at = old.updated_at
BEGIN
    UPDATE plans SET updated_at = CURRENT_TIMESTAMP WHERE id = new.id;
END;

CREATE TRIGGER IF NOT EXISTS trg_workflows_updated_at AFTER UPDATE ON workflows
WHEN new.updated_at = old.updated_at
BEGIN
    UPDATE workflows SET updated_at = CURRENT_TIMESTAMP WHERE id = new.id;
END;

CREATE TRIGGER IF NOT EXISTS trg_places_updated_at AFTER UPDATE ON places
WHEN new.updated_at = old.updated_at
BEGIN
    UPDATE places SET updated_at = CURRENT_TIMESTAMP WHERE id = new.id;
END;

-- =============================================================================
-- 8. SQL Views (Dissertation Operators & Legacy Compatibility)
-- =============================================================================

-- Operator: FindAvailableTasks (TIM)
-- Active/uncompleted tasks whose finish_to_start dependencies are all completed.
CREATE VIEW IF NOT EXISTS v_eligible_tasks AS
SELECT
    i.id,
    i.item_type,
    i.title,
    i.content,
    i.status,
    i.priority,
    i.workflow_id,
    w.name AS workflow_name,
    i.task_class_id,
    tc.code AS task_class_code,
    i.est_duration_min,
    i.sched_start_at,
    i.window_start_at,
    i.window_end_at,
    i.due_at,
    i.min_energy,
    i.preferred_mood,
    i.default_visibility
FROM items i
LEFT JOIN workflows w     ON w.id = i.workflow_id
LEFT JOIN task_classes tc ON tc.id = i.task_class_id
WHERE i.item_type = 'task'
  AND i.status IN ('inbox', 'active', 'scheduled')
  AND NOT EXISTS (
      SELECT 1
      FROM item_dependencies d
      JOIN items prior ON prior.id = d.prior_item_id
      WHERE d.item_id = i.id
        AND d.dependency_type = 'finish_to_start'
        AND prior.status != 'completed'
  );

-- Operator: QueryLocation via TaskClass -> LocationRole indirection (LIM)
-- Joins eligible tasks with both public Places and private UserPlaceRoles.
CREATE VIEW IF NOT EXISTS v_location_role_matches AS
SELECT
    et.id                AS item_id,
    et.title             AS item_title,
    et.priority,
    et.est_duration_min,
    et.task_class_code,
    lr.id                AS location_role_id,
    lr.code              AS location_role_code,
    tclr.suitability_score,
    'public_place'       AS place_scope,
    p.id                 AS place_id,
    NULL                 AS user_place_role_id,
    p.name               AS place_label,
    p.grid_cell_id,
    p.plus_code,
    'social_public_temporary' AS sensitivity_tier
FROM v_eligible_tasks et
JOIN task_class_location_roles tclr ON tclr.task_class_id = et.task_class_id
JOIN location_roles lr              ON lr.id = tclr.location_role_id
JOIN place_roles pr                 ON pr.location_role_id = lr.id
JOIN places p                       ON p.id = pr.place_id

UNION ALL

SELECT
    et.id                AS item_id,
    et.title             AS item_title,
    et.priority,
    et.est_duration_min,
    et.task_class_code,
    lr.id                AS location_role_id,
    lr.code              AS location_role_code,
    tclr.suitability_score,
    'private_user_place' AS place_scope,
    upr.place_id         AS place_id,
    upr.id               AS user_place_role_id,
    upr.alias_label      AS place_label,
    upr.grid_cell_id,
    NULL                 AS plus_code,
    upr.sensitivity_tier
FROM v_eligible_tasks et
JOIN task_class_location_roles tclr ON tclr.task_class_id = et.task_class_id
JOIN location_roles lr              ON lr.id = tclr.location_role_id
JOIN user_place_roles upr           ON upr.location_role_id = lr.id;

-- Operator: Activity-level Plan Health Review (TIM)
-- Compares completed task/event ratio against target_completion_rate.
CREATE VIEW IF NOT EXISTS v_plan_health AS
SELECT
    p.id AS plan_id,
    p.name AS plan_name,
    p.status AS plan_status,
    p.target_completion_rate,
    COUNT(DISTINCT w.id) AS workflow_count,
    COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') THEN i.id END) AS total_items,
    COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') AND i.status = 'completed' THEN i.id END) AS completed_items,
    ROUND(
        CASE
            WHEN COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') THEN i.id END) = 0 THEN 1.0
            ELSE 1.0 * COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') AND i.status = 'completed' THEN i.id END)
                 / COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') THEN i.id END)
        END,
        3
    ) AS completion_rate,
    CASE
        WHEN COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') THEN i.id END) = 0 THEN 'on_track'
        WHEN (1.0 * COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') AND i.status = 'completed' THEN i.id END)
              / COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') THEN i.id END)) >= p.target_completion_rate
            THEN 'on_track'
        WHEN (1.0 * COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') AND i.status = 'completed' THEN i.id END)
              / COUNT(DISTINCT CASE WHEN i.item_type IN ('task', 'event') THEN i.id END)) >= (p.target_completion_rate * 0.75)
            THEN 'at_risk'
        ELSE 'review_needed'
    END AS health_status
FROM plans p
LEFT JOIN workflows w ON w.plan_id = p.id
LEFT JOIN items i     ON i.workflow_id = w.id
GROUP BY p.id, p.name, p.status, p.target_completion_rate;

-- Operator: Latest Runtime User State (SIM)
CREATE VIEW IF NOT EXISTS v_latest_state AS
SELECT
    ss.id AS snapshot_id,
    ss.captured_at,
    lr.code AS current_location_role_code,
    lr.name AS current_location_role_name,
    ss.current_grid_cell_id,
    c.id AS active_corridor_id,
    c.name AS active_corridor_name,
    ss.available_minutes,
    ss.travel_mode,
    m.mood,
    m.intensity AS mood_intensity,
    m.energy_level,
    m.focus_level,
    ss.active_tag_ids_json,
    ss.notes
FROM state_snapshots ss
LEFT JOIN location_roles lr ON lr.id = ss.current_location_role_id
LEFT JOIN corridors c       ON c.id = ss.active_corridor_id
LEFT JOIN moods m           ON m.id = ss.mood_id
ORDER BY ss.captured_at DESC, ss.id DESC
LIMIT 1;

-- Privacy Gatekeeper View (PRIV)
-- Evaluates candidate disclosures against active DisclosurePolicies.
-- NEVER exposes private_latitude, private_longitude, or private_address.
CREATE VIEW IF NOT EXISTS v_safe_disclosures AS
SELECT
    i.id AS item_id,
    COALESCE(i.title, substr(i.content, 1, 60)) AS activity_summary,
    i.item_type,
    i.privacy_domain,
    dp.id AS policy_id,
    dp.name AS policy_name,
    ci.id AS circle_id,
    ci.name AS circle_name,
    ci.trust_tier,
    CASE
        WHEN dp.share_activity_instead_of_location = 1 AND dp.max_spatial_granularity = 'exact_coord'
            THEN 'location_role'
        WHEN ci.trust_tier = 'civic_plaza' AND dp.max_spatial_granularity = 'exact_coord'
            THEN 'grid_cell_300m'
        ELSE dp.max_spatial_granularity
    END AS effective_max_granularity,
    tc.code AS disclosed_activity_code,
    CASE
        WHEN dp.max_spatial_granularity = 'none' THEN NULL
        ELSE lr.code
    END AS disclosed_location_role,
    CASE
        WHEN dp.max_spatial_granularity IN ('grid_cell_300m', 'exact_coord')
             AND ci.trust_tier != 'self'
             AND p.is_public = 1
            THEN p.grid_cell_id
        WHEN dp.max_spatial_granularity = 'grid_cell_300m'
             AND upr.never_share_exact = 0
            THEN upr.grid_cell_id
        ELSE NULL
    END AS disclosed_grid_cell_id,
    dp.ttl_minutes,
    dp.allow_reshare
FROM items i
JOIN disclosure_policies dp ON dp.privacy_domain = i.privacy_domain AND dp.enabled = 1
JOIN circles ci             ON ci.id = dp.circle_id
LEFT JOIN task_classes tc   ON tc.id = i.task_class_id
LEFT JOIN task_class_location_roles tclr ON tclr.task_class_id = tc.id
    AND tclr.suitability_score = (
        SELECT MAX(t2.suitability_score)
        FROM task_class_location_roles t2
        WHERE t2.task_class_id = tc.id
    )
LEFT JOIN location_roles lr ON lr.id = tclr.location_role_id
LEFT JOIN place_roles pr    ON pr.location_role_id = lr.id
LEFT JOIN places p          ON p.id = pr.place_id
LEFT JOIN user_place_roles upr ON upr.location_role_id = lr.id
WHERE (i.default_visibility = 'plaza_ephemeral')
   OR (i.default_visibility = 'circle' AND ci.trust_tier != 'civic_plaza')
   OR (ci.trust_tier = 'self');

-- Backward-compatible v0 view matching legacy schema.sql `notes` table shape.
CREATE VIEW IF NOT EXISTS v_legacy_notes AS
SELECT
    id,
    content,
    created_at
FROM items
WHERE item_type = 'note'
ORDER BY created_at DESC;
