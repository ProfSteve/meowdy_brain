-- =============================================================================
-- Meowdy Brain — Example Seed Dataset (v1.0)
-- Demonstrates a commuter student / personal planning scenario synthesizing:
--   - Fall 2026 Semester Plan & Weekly Workflow with DAG dependencies
--   - "Buy milk on the evening corridor" real-time errand bundling
--   - Freeform note, task, and fixed event entries in unified `items`
--   - Hierarchical typed Tag Tree (topic, location_role, mood, workflow, civic)
--   - Public Places (aligned with 300m grid cells & Plus Codes) vs. private Home/Work
--   - Moods, runtime StateSnapshot, Circles, Contacts, DisclosurePolicies
--   - Cached meowdy_catalog scooter/transit MobilitySignal
-- =============================================================================

PRAGMA foreign_keys = ON;

-- 1. Task Classes & Location Roles (LIM indirection)
INSERT INTO task_classes (id, code, name, description, default_duration_min, typical_energy) VALUES
    (1, 'reading',       'Course Reading',     'Focused reading and note synthesis',       45, 4),
    (2, 'lab_prep',      'Lab Preparation',    'Pre-lab setup and coding exercises',       60, 4),
    (3, 'attend_class',  'Attend Class',       'Scheduled lecture or lab session',         90, 3),
    (4, 'grocery',       'Grocery Errand',     'Pick up everyday food or household items', 20, 2),
    (5, 'light_review',  'Light Flashcards',   'Low-energy review suitable for transit',   15, 1),
    (6, 'civic_meeting', 'Civic Meetup',       'Optional community plaza check-in',        30, 3);

INSERT INTO location_roles (id, code, name, description, is_civic_shareable) VALUES
    (1, 'quiet_study',   'Quiet Study Space',  'Desk, Wi-Fi, and low ambient noise',       1),
    (2, 'classroom',     'Classroom / Lab',    'Scheduled campus instructional room',      1),
    (3, 'grocery',       'Grocery Store',      'Fresh food and staple shopping',           1),
    (4, 'transit_corridor', 'Transit Corridor','Bus, bike, or scooter travel segment',     1),
    (5, 'civic_plaza',   'Civic Plaza',        'Public gathering point on Meowdy Grid',    1),
    (6, 'home',          'Home Anchor',        'Private residential base',                 0),
    (7, 'work',          'Work Anchor',        'Semi-public workplace / studio',           0);

INSERT INTO task_class_location_roles (task_class_id, location_role_id, suitability_score, notes) VALUES
    (1, 1, 5, 'Library or quiet cafe is ideal'),
    (1, 6, 4, 'Home desk works when quiet'),
    (2, 1, 5, 'Requires reliable laptop workspace'),
    (2, 2, 4, 'Campus lab open hours'),
    (3, 2, 5, 'Fixed campus room'),
    (4, 3, 5, 'Any grocery along evening corridor'),
    (5, 4, 4, 'Audio/flashcards on bus or waiting'),
    (5, 1, 3, 'Also fine during short library break'),
    (6, 5, 5, 'Public neighborhood plaza');

-- 2. Public Places (strictly public/civic, is_public = 1)
INSERT INTO places (id, name, address, city, state, postal_code, latitude, longitude, plus_code, grid_cell_id, census_tlid, catalog_source, external_ref, is_public) VALUES
    (1, 'Downtown Campus Library', '1400 Washington Ave', 'Albany', 'NY', '12222', 42.6860, -73.8235, '87J8M5PG+CM', 'albany_r14_c22', '36001001420', 'meowdy_catalog', 'poi_lib_01', 1),
    (2, 'Science Hall Room 204',   '1400 Washington Ave', 'Albany', 'NY', '12222', 42.6852, -73.8241, '87J8M5PG+39', 'albany_r14_c21', '36001001421', 'meowdy_catalog', 'poi_sci_204', 1),
    (3, 'Lark St Corner Market',   '218 Lark St',         'Albany', 'NY', '12210', 42.6567, -73.7640, '87J8M64P+M9', 'albany_r08_c35', '36001008910', 'meowdy_catalog', 'poi_gro_03', 1),
    (4, 'Washington Park Plaza',   '399 State St',        'Albany', 'NY', '12210', 42.6558, -73.7704, '87J8M64H+8R', 'albany_r08_c33', '36001008905', 'meowdy_place',   'plaza_wash_park', 1);

INSERT INTO place_roles (place_id, location_role_id, source, confidence) VALUES
    (1, 1, 'curated', 1.0),
    (2, 2, 'curated', 1.0),
    (3, 3, 'curated', 0.95),
    (4, 5, 'meowdy_place', 1.0);

-- 3. Privacy-Isolated Personal Places (UserLocationClass equivalent)
-- Private coordinates stay strictly inside user_place_roles with never_share_exact = 1.
INSERT INTO user_place_roles (id, alias_label, location_role_id, sensitivity_tier, place_id, private_address, private_latitude, private_longitude, grid_cell_id, never_share_exact) VALUES
    (1, 'Home Apartment', 6, 'home_private_permanent',          NULL, '42 Private Lane (redacted demo)', 42.6601, -73.7812, 'albany_r09_c30', 1),
    (2, 'Campus Office',  7, 'work_semi_public_semi_permanent', 1,    NULL,                              NULL,    NULL,     'albany_r14_c22', 1);

-- 4. Commute Corridor (low-precision 300m grid sequence)
INSERT INTO corridors (id, name, origin_user_place_id, origin_place_id, dest_user_place_id, dest_place_id, departure_at, arrival_at, travel_mode, grid_cells_json, est_travel_min, est_cost_cents) VALUES
    (1, 'Campus to Home (Evening)', NULL, 2, 1, NULL, '2026-10-14 17:15:00', '2026-10-14 17:45:00', 'transit',
     '["albany_r14_c21","albany_r12_c25","albany_r10_c29","albany_r08_c35","albany_r09_c30"]', 30, 150);

-- 5. Cached External Mobility Signal (meowdy_catalog / meowdy_place)
INSERT INTO mobility_signals (id, source_system, grid_cell_id, signal_type, payload_json, observed_at, expires_at) VALUES
    (1, 'meowdy_catalog', 'albany_r14_c21', 'gtfs_next_bus',
     '{"route":"CDTA-11","headsign":"Downtown","eta_min":6,"wheelchair_accessible":true}',
     '2026-10-14 17:09:00', '2026-10-14 17:24:00'),
    (2, 'gbfs', 'albany_r08_c35', 'dock_availability',
     '{"provider":"CDPHP-Cycle","bikes_available":4,"scooters_available":2}',
     '2026-10-14 17:10:00', '2026-10-14 17:20:00');

-- 6. Plans & Reusable Workflow Templates (TIM)
INSERT INTO plans (id, name, description, horizon_start, horizon_end, status, target_completion_rate, review_cadence_days) VALUES
    (1, 'Fall 2026 Informatics', 'Complete core InfoSci coursework while keeping commute stress low.', '2026-09-01', '2026-12-18', 'active', 0.80, 30),
    (2, 'Household Rhythm',      'Keep weekly errands bundled onto existing transit corridors.',        '2026-09-01', '2026-12-31', 'active', 0.75, 14);

INSERT INTO workflow_templates (id, name, description, recurrence_rule, is_shareable) VALUES
    (1, 'Weekly Course Module', 'Reading -> Lab Prep -> Attend Class with optional flashcard review.', 'FREQ=WEEKLY;BYDAY=WE', 1);

INSERT INTO workflow_template_steps (id, template_id, step_key, title, item_type, task_class_id, est_duration_min, prior_step_key, dependency_type, relative_day_offset) VALUES
    (1, 1, 'read',   'Complete weekly reading', 'task',  1, 45, NULL,       'finish_to_start', -2),
    (2, 1, 'lab',    'Finish lab prep script',  'task',  2, 60, 'read',     'finish_to_start', -1),
    (3, 1, 'class',  'Attend seminar session',  'event', 3, 90, 'lab',      'soft_prefers',     0);

INSERT INTO workflows (id, plan_id, template_id, name, description, start_date, end_date, terminal_item_id, status) VALUES
    (1, 1, 1,    'Week 7: Spatial Privacy', 'Reading, lab prep, and Wednesday seminar.', '2026-10-12', '2026-10-18', 3, 'active'),
    (2, 2, NULL, 'Week 7: Errands',         'Corridor-bundled household tasks.',         '2026-10-12', '2026-10-18', 5, 'active');

-- 7. Unified Items (Notes, Tasks, Events)
INSERT INTO items (id, item_type, title, content, status, priority, task_class_id, workflow_id, est_duration_min, actual_duration_min, sched_start_at, sched_end_at, window_start_at, window_end_at, due_at, min_energy, preferred_mood, privacy_domain, default_visibility, source, completed_at) VALUES
    (1, 'task',  'Read Ch. 4: Location Roles',  'Summarize how TaskClass decouples errands from raw GPS.', 'completed', 2, 1, 1, 45, 40, NULL, NULL, NULL, NULL, '2026-10-13 21:00:00', 3, 'focused', 'informational', 'private', 'workflow_template', '2026-10-13 18:10:00'),
    (2, 'task',  'Build Lab 7 role-query SQL',  'Write SQLite view joining task_classes to location_roles.', 'active',    1, 2, 1, 60, NULL, NULL, NULL, '2026-10-14 13:00:00', '2026-10-14 15:30:00', '2026-10-14 15:30:00', 4, 'focused', 'informational', 'private', 'workflow_template', NULL),
    (3, 'event', 'INF 520 Seminar',             'Discuss asymmetric social graphs in Science Hall 204.', 'scheduled', 1, 3, 1, 90, NULL, '2026-10-14 15:45:00', '2026-10-14 17:15:00', NULL, NULL, NULL, 3, 'focused', 'location', 'circle', 'calendar_sync', NULL),
    (4, 'task',  'Review privacy flashcards',   'Quick spaced-repetition pass while waiting for bus.', 'active',    3, 5, 1, 15, NULL, NULL, NULL, NULL, NULL, '2026-10-15 23:00:00', 1, 'foggy', 'informational', 'private', 'manual', NULL),
    (5, 'task',  'Buy milk & oats',             'Stop along evening corridor before heading home.', 'active',    2, 4, 2, 15, NULL, NULL, NULL, '2026-10-14 17:15:00', '2026-10-14 19:00:00', '2026-10-14 20:00:00', 2, 'neutral', 'location', 'private', 'nlp_capture', NULL),
    (6, 'note',  'PIM privacy insight',         'Privacy is only as good as the least private person in your group; prefer sharing roles over coordinates.', 'active', 3, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, 'reflective', 'informational', 'private', 'manual', NULL),
    (7, 'task',  'Post study-coffee check-in',  'Optional 15-min civic plaza ping near Washington Park.', 'active', 4, 6, 2, 20, NULL, NULL, NULL, '2026-10-15 11:00:00', '2026-10-15 13:00:00', NULL, 2, 'joyful', 'location', 'plaza_ephemeral', 'manual', NULL),
    (8, 'task',  'Draft seminar reflection',    'Blocked until INF 520 Seminar completes.', 'active', 2, 1, 1, 30, NULL, NULL, NULL, NULL, NULL, '2026-10-16 20:00:00', 3, 'reflective', 'informational', 'private', 'workflow_template', NULL);

-- DAG Dependencies:
--   Item 2 (Lab prep) depends on Item 1 (Reading — COMPLETED -> Item 2 IS eligible!)
--   Item 8 (Reflection) depends on Item 3 (Seminar — SCHEDULED -> Item 8 is BLOCKED!)
INSERT INTO item_dependencies (item_id, prior_item_id, workflow_id, dependency_type) VALUES
    (2, 1, 1, 'finish_to_start'),
    (3, 2, 1, 'soft_prefers'),
    (8, 3, 1, 'finish_to_start');

-- 8. Hierarchical Typed Tag Tree
INSERT INTO tags (id, name, facet, parent_id, description, color, is_shared) VALUES
    (1, 'pim',          'topic',         NULL, 'Personal Information Management',        '#3b82f6', 0),
    (2, 'privacy',      'topic',         1,    'Social & location privacy theory',       '#6366f1', 1),
    (3, 'quiet_study',  'location_role', NULL, 'Quiet focus environment',                '#10b981', 1),
    (4, 'grocery',      'location_role', NULL, 'Grocery & everyday shopping',            '#f59e0b', 1),
    (5, 'focused',      'mood',          NULL, 'Deep work readiness',                    '#8b5cf6', 0),
    (6, 'foggy',        'mood',          NULL, 'Low-energy / light review only',         '#94a3b8', 0),
    (7, 'week7_course', 'workflow',      NULL, 'Week 7 Spatial Privacy module',          '#06b6d4', 0),
    (8, 'plaza',        'civic',         NULL, 'Meowdy Place civic grid integration',    '#ec4899', 1);

INSERT INTO item_tags (item_id, tag_id, confidence, source) VALUES
    (1, 1, 1.0, 'manual'),
    (1, 2, 1.0, 'manual'),
    (1, 7, 1.0, 'workflow_template'),
    (2, 1, 1.0, 'manual'),
    (2, 3, 0.9, 'nlp_capture'),
    (2, 5, 1.0, 'manual'),
    (2, 7, 1.0, 'workflow_template'),
    (4, 2, 1.0, 'manual'),
    (4, 6, 1.0, 'manual'),
    (5, 4, 1.0, 'nlp_capture'),
    (6, 1, 1.0, 'manual'),
    (6, 2, 1.0, 'manual'),
    (7, 8, 1.0, 'manual');

-- 9. Moods & Runtime State Snapshot (SIM)
INSERT INTO moods (id, mood, intensity, energy_level, focus_level, notes, timestamp) VALUES
    (1, 'focused', 8, 4, 5, 'Quiet corner on 2nd floor of library', '2026-10-14 13:15:00'),
    (2, 'foggy',   6, 2, 2, 'Post-seminar commute window',          '2026-10-14 17:16:00');

INSERT INTO state_snapshots (id, captured_at, current_location_role_id, current_grid_cell_id, active_corridor_id, available_minutes, travel_mode, mood_id, active_tag_ids_json, notes) VALUES
    (1, '2026-10-14 13:16:00', 1, 'albany_r14_c22', NULL, 90, 'transit', 1, '[1,5]', 'Deep study block before seminar'),
    (2, '2026-10-14 17:16:00', 4, 'albany_r14_c21', 1,    30, 'transit', 2, '[4]',   'Heading home; check corridor errands');

-- 10. Social Trust, Circles, Disclosure Policies & Audit Log (PRIV)
INSERT INTO circles (id, name, description, trust_tier, default_max_granularity) VALUES
    (1, 'Self Only',       'Local-only personal views (full precision)',       'self',        'exact_coord'),
    (2, 'Study Group',     'Symmetric classmates sharing weekly progress',     'trusted',     'corridor'),
    (3, 'Civic Plaza',     'Anonymous/ephemeral 300m grid via meowdy_place',   'civic_plaza', 'grid_cell_300m');

INSERT INTO contacts (id, display_name, handle, relationship_symmetry, tie_duration, prior_knowledge) VALUES
    (1, 'Maya Patel', '@maya', 'symmetric',            'long_term', 'established'),
    (2, 'Sam Rivera', '@sam',  'asymmetric_following', 'short_term', 'minimal');

INSERT INTO circle_members (circle_id, contact_id) VALUES
    (2, 1);

INSERT INTO disclosure_policies (id, name, circle_id, privacy_domain, max_spatial_granularity, share_activity_instead_of_location, ttl_minutes, allow_reshare, enabled) VALUES
    (1, 'Self Full View',         1, 'informational', 'exact_coord',    0, NULL, 0, 1),
    (2, 'Self Location View',     1, 'location',      'exact_coord',    0, NULL, 0, 1),
    (3, 'Study Group Activity',   2, 'location',      'corridor',       1, 120,  0, 1),
    (4, 'Plaza 15-min Check-in',  3, 'location',      'grid_cell_300m', 1, 15,   0, 1);

INSERT INTO disclosure_log (id, item_id, policy_id, target_channel, emitted_granularity, emitted_payload_summary, emitted_at, expires_at, revoked_at) VALUES
    (1, 7, 4, 'meowdy_place:albany_r08_c33', 'grid_cell_300m', 'Activity: civic_meeting near Washington Park (15m TTL)', '2026-10-15 11:00:00', '2026-10-15 11:15:00', NULL);
