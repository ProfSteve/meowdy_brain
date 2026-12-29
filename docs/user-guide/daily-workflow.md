# Daily Workflow

Traditional to-do apps fail in the real world because they give you one flat list regardless of whether you have 12 minutes on a bus or 90 quiet minutes at a library desk. Meowdy Brain filters your day through **current state**, not just due dates.

## 1. Low-Friction Capture

Drop anything into the inbox as a single `note` item:

- *"Read Ch. 4 before Wednesday seminar"*
- *"Buy milk & oats"*
- *"Idea: privacy is only as good as the least private person in your group"*

You never have to fill out every field up front. Later (manually or via optional NLP suggestions), an item can be **progressively structured**:

- Promote a note to a `task` or time-anchored `event`.
- Add an estimated duration (e.g., `15 min`).
- Assign a **Task Class** (e.g., `grocery`, `reading`, `light_review`).
- Optionally attach it to a **Workflow** or add a prerequisite dependency.

## 2. Check In With Your State (SIM)

Before asking *"What should I do next?"*, record a lightweight **State Snapshot**:

- **Where (coarse role or cell):** `quiet_study` (or heading along `Campus → Home`)
- **How much time:** e.g., `90 min` before seminar, or `15 min` waiting for the bus
- **Mood / Energy / Focus:** e.g., `focused` (energy 4/5, focus 5/5) vs. `foggy` (energy 2/5, focus 2/5)

### Why Mood Matters

| Your Current State | Good Match | Bad Match |
| --- | --- | --- |
| `focused` · 90 min · `quiet_study` | Lab prep SQL (`min_energy: 4`, `60 min`) | Scrolling errands |
| `foggy` · 15 min · `transit_corridor` | Flashcard review (`min_energy: 1`, `15 min`) | Writing a seminar paper |
| `neutral` · 30 min · Evening corridor | Buy milk & oats (`grocery`, `15 min`) | Deep coding session |

## 3. Walkthrough: "Buy Milk on the Corridor"

In Lackey (2013), a classic real-time planning problem is receiving a mid-commute request to buy milk on the way home:

1. **Request arrives** — *"Buy milk & oats"* enters as a `task` with Task Class `grocery` (no specific store hardcoded).
2. **Role resolution** — `grocery` maps to Location Role `grocery`, which matches public places along your active **Corridor** (`Campus to Home (Evening)` represented as coarse 300m grid cells).
3. **Consolidation** — Any other pending errands linked to `grocery` (or the same corridor cell) surface together so one detour handles multiple tasks.
4. **Low-precision mobility check** — Cached `meowdy_catalog` signals show the next bus (`CDTA-11`, ETA 6 min) and nearby bike-share availability (`4 bikes` near Lark St).
5. **Action & update** — Completing the stop marks the errand `completed` and keeps your evening home anchor private.

## 4. Weekly Commuter Rhythm

A typical student or commuter week in the seed dataset flows like this:

- **Sunday / Monday (Activity & Action planning):** Instantiate the `Weekly Course Module` workflow template (*Reading → Lab Prep → Attend Seminar*).
- **Mid-week (Operational execution):** Complete `Reading`, which automatically unlocks `Lab Prep` inside `v_eligible_tasks`. Meanwhile, `Draft seminar reflection` stays hidden from your active queue until the seminar finishes.
- **On the move:** Use `foggy` + `transit_corridor` tags to grab 15-minute review wins instead of losing commute time.
- **End of week (Reflect):** Check `v_plan_health`—if a plan repeatedly slips below target, revise the estimate or gracefully pause it.
