# Processing Lifecycle

These sequence diagrams trace the five core runtime flows through Meowdy Brain's subsystems.

## 1. Quick Capture & Progressive Structuring

```mermaid
sequenceDiagram
    actor User
    participant CAP as Capture Service
    participant DB as SQLite DB
    participant NLP as Optional Parser

    User->>CAP: "Buy milk & oats on way home"
    CAP->>DB: INSERT items (type='note', status='inbox')
    DB-->>CAP: item_id = 5
    CAP-->>User: Saved immediately (0 required fields)
    opt User enables smart suggestions
        CAP->>NLP: Suggest facets for item_id = 5
        NLP-->>CAP: type='task', class='grocery', dur=15m, role='grocery'
        CAP-->>User: Show one-click confirm chip
        User->>CAP: Accept suggestion
        CAP->>DB: UPDATE items + INSERT item_tags (source='nlp_capture')
    end
```

## 2. "What Can I Do Right Now?" (SIM Context Query)

```mermaid
sequenceDiagram
    actor User
    participant SIM as SIM Context Matcher
    participant TIM as v_eligible_tasks
    participant LIM as v_location_role_matches
    participant DB as SQLite DB

    User->>SIM: Set mood='foggy', energy=2, avail=20m, role='transit_corridor'
    SIM->>DB: INSERT moods + state_snapshots
    SIM->>TIM: Fetch unblocked tasks
    TIM-->>SIM: Eligible task set
    SIM->>LIM: Match roles & public/private anchors
    LIM-->>SIM: Candidate task-place pairs
    SIM->>SIM: Filter by time <= 20m, energy <= 2, active ContextStack tags
    SIM-->>User: Ranked shortlist (e.g., "Review privacy flashcards - 15m")
```

## 3. Mid-Commute Corridor Rerouting

```mermaid
sequenceDiagram
    actor User
    participant LIM as LIM Resolver
    participant CAT as mobility_signals
    participant DB as SQLite DB

    User->>LIM: Heading home along corridor_id=1 ("Campus to Home")
    LIM->>DB: Fetch corridor grid_cells_json
    LIM->>DB: Match eligible tasks with public places in corridor cells
    DB-->>LIM: "Buy milk & oats" -> Lark St Corner Market (albany_r08_c35)
    LIM->>CAT: Query cached GTFS/GBFS for albany_r14_c21 & albany_r08_c35
    CAT-->>LIM: CDTA-11 ETA 6m; 4 bikes near Lark St
    LIM-->>User: Suggest bundled stop + transit note (home coords remain private)
```

## 4. Monthly Plan Health Evaluation

```mermaid
sequenceDiagram
    participant Sched as Review Cadence Trigger
    participant TIM as v_plan_health
    actor User

    Sched->>TIM: Query plans where review_cadence_days elapsed
    TIM-->>Sched: completion_rate vs target_completion_rate
    alt on_track
        Sched-->>User: Summary badge ("On track")
    else at_risk or review_needed
        Sched-->>User: Prompt: Revise estimates / Pause / Abandon plan
        User->>TIM: Update plan status or trim weekly template
    end
```

## 5. Privacy-Gated Civic Plaza Share (`meowdy_place`)

```mermaid
sequenceDiagram
    actor User
    participant Gate as Privacy Gatekeeper
    participant View as v_safe_disclosures
    participant Log as disclosure_log
    participant Place as meowdy_place

    User->>Gate: Share item_id=7 to Circle "Civic Plaza"
    Gate->>View: Evaluate policy_id=4 (max='grid_cell_300m', ttl=15m)
    View-->>Gate: Activity: civic_meeting, cell: albany_r08_c33 (no coords)
    Gate->>Gate: Verify granularity <= grid_cell_300m & finite TTL
    Gate->>Log: INSERT audit record (expires_at = now + 15m)
    Gate->>Place: POST ephemeral message to cell albany_r08_c33
    Place-->>Gate: 201 Created (auto-pruned after 15m)
    Gate-->>User: Shared + revocable audit link
```
