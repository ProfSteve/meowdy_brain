# Glossary

**Activity Planning**
: Top-level planning horizon focused on long-term goals, resource realism, and whether to continue, revise, or abandon a `Plan`.

**Action Planning**
: Mid-level planning horizon focused on organizing tasks into sequenced `Workflows` and monitoring progress toward milestones.

**Circle**
: A multi-membership audience group (`circles`) associated with a `trust_tier` and default maximum spatial disclosure granularity.

**Context Stack**
: The active set of tags pushed by the user (or inferred from `StateSnapshot`) used to filter items via strict `AND` intersection.

**Corridor**
: A time-bounded travel path between two anchors represented as a coarse sequence of 300m × 300m grid cells (`grid_cells_json`) rather than turn-by-turn GPS breadcrumbs.

**Disclosure Lens / Policy**
: An explicit rule (`disclosure_policies`) controlling what privacy domain, maximum spatial granularity, TTL, and activity-vs-location projection applies when sharing to a `Circle` or civic channel.

**Item**
: The unified knowledge/action entity (`items`) representing a `note`, `task`, or `event`.

**LIM (Location Information Management)**
: Subsystem responsible for resolving `TaskClass → LocationRole → Place | UserPlaceRole`, matching `Corridors`, and caching `MobilitySignals`.

**Location Role**
: A capability abstraction describing *what a place enables* (e.g., `quiet_study`, `grocery`, `civic_plaza`) rather than its raw address or coordinates.

**Mobility Signal**
: Read-only cached snapshot of external transit (GTFS), micromobility (GBFS), weather, or civic grid data from `meowdy_catalog` or `meowdy_place`.

**Operational Planning**
: Near-term execution horizon answering *"What eligible tasks fit my current time window, corridor, and mood?"*

**Plan**
: An Activity-level goal container (`plans`) with a `target_completion_rate` used by `v_plan_health` to detect chronic slippage.

**SIM (State Information Management)**
: Subsystem tracking the user's current operational state—coarse location/corridor, available minutes, travel mode, mood, energy, and focus—to rank eligible items.

**Spatial Granularity Ladder**
: Ordered disclosure precision scale from least to most revealing: `none` (0) < `location_role` (1) < `corridor` (2) < `grid_cell_300m` (3) < `exact_coord` (4).

**Tag Facet**
: Orthogonal classification dimension (`topic`, `location_role`, `task_class`, `mood`, `workflow`, `privacy_scope`, `civic`) applied to every tag in the Tag Tree.

**Task Class**
: A functional activity archetype (`task_classes`, e.g., `reading`, `grocery`) bridging `items` to suitable `location_roles`.

**TIM (Task Information Management)**
: Subsystem managing `plans`, `workflow_templates`, `workflows`, unified `items`, and acyclic `item_dependencies` (DAG).

**User Place Role**
: Privacy-isolated personal anchor (`user_place_roles`, e.g., `home`, `work`) separated from public `places` with a `sensitivity_tier` and `never_share_exact` guard.

**Workflow / Workflow Template**
: A `workflow_template` is a reusable, place-agnostic blueprint of steps and dependencies; a `workflow` is a concrete dated instance attached to a `plan`.
