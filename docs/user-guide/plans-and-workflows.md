# Plans & Workflows

Most task managers collapse everything into one flat list. Meowdy Brain adopts the **three-tier planning model** from Personal Information Management research (Parrila & Dash 1996; Lackey 2013):

| Horizon | Question It Answers | Meowdy Brain Construct | Typical Cadence |
| --- | --- | --- | --- |
| **Activity Planning** | *Which larger goals are worth my time?* | `plans` + `v_plan_health` | Monthly / Semester |
| **Action Planning** | *How do these tasks fit together in sequence?* | `workflow_templates`, `workflows`, `item_dependencies` | Weekly |
| **Operational Planning** | *What can I actually do right now?* | `v_eligible_tasks` + `state_snapshots` | Hourly / Daily |

## Workflows: Turning Lists Into Ready Queues

A **Workflow** groups related tasks and appointments around a short-term milestone (like *Week 7: Spatial Privacy*). Dependencies define what unlocks what:

```mermaid
flowchart LR
    T1["Read Ch. 4\n(completed)"] -- "finish_to_start" --> T2["Build Lab 7 SQL\n(ELIGIBLE NOW)"]
    T2 -. "soft_prefers" .-> E3["INF 520 Seminar\n(scheduled 15:45)"]
    E3 -- "finish_to_start" --> T8["Draft Reflection\n(BLOCKED)"]
```

- **`finish_to_start`** — Hard prerequisite. The next task stays out of your eligible queue until the prior task is `completed`.
- **`start_to_start`** — Both tasks can progress once the first begins.
- **`soft_prefers`** — Recommended ordering without hard-blocking execution.

## Reusable Workflow Templates

Because recurring routines (weekly coursework, monthly bill review, packing checklists) share structure even when dates and locations change, Meowdy Brain separates:

- **`workflow_templates`** — Place-agnostic blueprints you can reuse every week (and optionally share with classmates or friends).
- **`workflows`** — Concrete instances bound to real dates and a specific `plan`.

## Plan Health Without Backlog Guilt

The #1 reason people abandon PIM systems is *silent backlog guilt*—staring at 80 overdue items from an unrealistic plan.

Every `plan` stores a **`target_completion_rate`** (default `0.75`). The `v_plan_health` view summarizes completed tasks/events relative to total items:

| Health Status | Meaning | Suggested Action |
| --- | --- | --- |
| `on_track` | Completion rate ≥ target | Keep going! |
| `at_risk` | Completion rate ≥ 75% of target | Trim low-value tasks or rebalance next week's corridor. |
| `review_needed` | Completion rate < 75% of target | Pause, rescope, or gracefully **abandon** the plan—stop carrying dead weight. |
