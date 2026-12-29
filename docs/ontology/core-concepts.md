# Core Concepts

This reference summarizes every class, relationship, and formal invariant defined in `ontology/meowdy_brain.yaml` (version `1.0.0`).

## Classes by Domain

### 1. Knowledge & Context (`kb`)

| Class | Parent / Alignment | Purpose |
| --- | --- | --- |
| `mb:Item` | `prov:Entity` (abstract) | Super-concept uniting `Note`, `Task`, and `Event` for progressive structuring. |
| `mb:Note` | `mb:Item` | Freeform capture, observation, or reference (`item_type = note`). |
| `mb:Task` | `mb:Item` | Unscheduled or windowed actionable item (`item_type = task`). |
| `mb:Event` | `mb:Item`, `time:ProperInterval` | Time-anchored appointment establishing fixed corridors (`item_type = event`). |
| `mb:Tag` | `skos:Concept` | Typed (`TagFacet`), hierarchical (`broaderTag`) label forming the Tag Tree. |
| `mb:ContextStack` | — | Transient ordered set of active tags evaluated via strict `AND` intersection. |

### 2. Task Information Management (`tim`)

| Class | Alignment | Purpose |
| --- | --- | --- |
| `mb:Plan` | — | Activity-level long-horizon goal container with `target_completion_rate` and `review_cadence_days`. |
| `mb:WorkflowTemplate` | — | Reusable, place-agnostic blueprint encoding recurring task structures. |
| `mb:WorkflowTemplateStep` | — | Abstract step node inside a `WorkflowTemplate` referencing a `TaskClass`. |
| `mb:WorkflowInstance` | — | Concrete short-horizon (typically weekly) sequence of items culminating in an optional terminal item. |
| `mb:TaskDependency` | — | Reified DAG edge (`finish_to_start`, `start_to_start`, `soft_prefers`) between `Item` nodes. |
| `mb:TimeConstraint` | `time:TemporalEntity` | Distinguishes fixed start/end (`sched_*`), flexible windows (`window_*`), deadlines (`due_at`), and estimated vs. actual durations. |
| `mb:PlanHealthMetric` | — | Derived evaluation (`on_track`, `at_risk`, `review_needed`) comparing completion rate against plan target. |

### 3. Location Information Management (`lim`)

| Class | Alignment | Purpose |
| --- | --- | --- |
| `mb:TaskClass` | — | Functional activity archetype (e.g., `reading`, `grocery`, `lab_prep`). |
| `mb:LocationRole` | — | Capability abstraction describing what a place enables (e.g., `quiet_study`, `grocery`, `civic_plaza`). |
| `mb:Place` | `geo:Feature` | Strictly public/civic physical location (`is_public = true`), aligned with Plus Codes and 300m `grid_cell_id`. |
| `mb:PlaceRoleBinding` | — | Many-to-many assignment binding a `Place` to a `LocationRole` with `source` and `confidence`. |
| `mb:UserPlaceRole` | `owl:disjointWith mb:Place` | Privacy-isolated personal anchor (`home`, `work`) with `sensitivity_tier` and `never_share_exact`. |
| `mb:Corridor` | — | Time-bounded travel path between anchors stored as coarse 300m grid cells (`grid_cells_json`). |
| `mb:MobilitySignal` | — | Read-only cached snapshot from `meowdy_catalog` (GTFS/GBFS/weather) or `meowdy_place`. |

### 4. State Information Management (`sim`)

| Class | Purpose |
| --- | --- |
| `mb:MoodEntry` | Cognitive/emotional observation (`mood`, `intensity` 1–10, `energy_level` 1–5, `focus_level` 1–5). |
| `mb:StateSnapshot` | Runtime operational context: coarse role/cell, active corridor, `available_minutes`, `travel_mode`, `mood`, and active tags. |
| `mb:EligibilityEvaluation` | Derived score combining TIM dependency readiness, time fit, LIM role/corridor match, and SIM mood/energy fit. |

### 5. Social Trust & Privacy (`priv`)

| Class | Alignment | Purpose |
| --- | --- | --- |
| `mb:Contact` | `foaf:Person` | Collaborator modeled with `relationship_symmetry`, `tie_duration`, and `prior_knowledge`. |
| `mb:Circle` | `foaf:Group` | Multi-membership audience set bounding `trust_tier` and `default_max_granularity`. |
| `mb:DisclosurePolicy` | — | Explicit rule capping `max_spatial_granularity`, activity projection, `ttl_minutes`, and `allow_reshare`. |
| `mb:DisclosureEvent` | `prov:Activity` | Immutable audit record of any outbound share, including expiry and revocation timestamps. |

## Key Object Properties

| Property | Domain | Range | Cardinality | Inverse / Notes |
| --- | --- | --- | --- | --- |
| `mb:hasTag` | `mb:Item` | `mb:Tag` | `0..*` | Inverse `mb:tagsItem` |
| `mb:broaderTag` | `mb:Tag` | `mb:Tag` | `0..1` | Sub-property of `skos:broader` |
| `mb:hasWorkflow` | `mb:Plan` | `mb:WorkflowInstance` | `0..*` | Inverse `mb:belongsToPlan` |
| `mb:instantiatedFrom` | `mb:WorkflowInstance` | `mb:WorkflowTemplate` | `0..1` | Links concrete workflow to reusable blueprint |
| `mb:containsItem` | `mb:WorkflowInstance` | `mb:Item` | `0..*` | Inverse `mb:partOfWorkflow` |
| `mb:hasTerminalItem` | `mb:WorkflowInstance` | `mb:Item` | `0..1` | Terminal milestone item per workflow |
| `mb:dependsOn` | `mb:Item` | `mb:Item` | `0..*` | Inverse `mb:enablesItem` (acyclic DAG) |
| `mb:hasTaskClass` | `mb:Item` | `mb:TaskClass` | `0..1` | Decouples task from address |
| `mb:requiresRole` | `mb:TaskClass` | `mb:LocationRole` | `0..*` | Weighted by `suitability_score` (1–5) |
| `mb:fulfilledByPlace` | `mb:LocationRole` | `mb:Place` | `0..*` | Public fulfillment (`mb:servesRole`) |
| `mb:fulfilledByUserPlace` | `mb:LocationRole` | `mb:UserPlaceRole` | `0..*` | Private fulfillment |
| `mb:memberOfCircle` | `mb:Contact` | `mb:Circle` | `0..*` | Multi-membership audience sets |
| `mb:governsCircle` | `mb:DisclosurePolicy` | `mb:Circle` | `1..1` | Policy scope binding |

## Formal Invariants

| ID | Rule |
| --- | --- |
| `INV-TIM-01` | `TaskDependency` graph MUST be a Directed Acyclic Graph (no self-loops, no directed cycles). |
| `INV-TIM-02` | An item is eligible under `finish_to_start` only when all prior `finish_to_start` items have `status = completed`. |
| `INV-LIM-01` | `mb:Place` contains ONLY public/civic locations (`is_public = true`). Private residences belong strictly in `mb:UserPlaceRole`. |
| `INV-LIM-02` | Task-to-location resolution MUST traverse `TaskClass -> LocationRole` rather than storing coordinates on `Item`. |
| `INV-PRIV-01` | Private coordinates MUST NEVER be emitted externally when `never_share_exact = true` or when `max_spatial_granularity < exact_coord`. |
| `INV-PRIV-02` | Every outbound share MUST evaluate a `DisclosurePolicy`, write a `DisclosureEvent`, and default to activity-over-location projection. |
| `INV-PRIV-03` | Civic plaza shares to `meowdy_place` MUST NOT exceed `grid_cell_300m` and MUST carry a finite TTL (default 15 minutes). |
| `INV-SIM-01` | `ContextStack` filtering uses strict `AND` intersection (`HAVING COUNT(DISTINCT tag) = N`). |
