# Tags & Context Stack

Early Meowdy Brain prototypes introduced the idea of a **Tag Tree** where you *"explore your concepts and push tags into your current context."* In the unified v1 design, every tag carries two extra powers:

1. **A Facet** (what *kind* of tag it is).
2. **An optional Parent** (so tags form a clean tree instead of a flat pile).

## The Seven Tag Facets

| Facet | Prefix Convention | Purpose | Example |
| --- | --- | --- | --- |
| `topic` | `topic:` | Knowledge subjects & themes | `topic:pim`, `topic:privacy` |
| `location_role` | `role:` | Capabilities a place provides | `role:quiet_study`, `role:grocery` |
| `task_class` | `class:` | Activity types for LIM matching | `class:reading`, `class:lab_prep` |
| `mood` | `mood:` | Cognitive/emotional readiness | `mood:focused`, `mood:foggy` |
| `workflow` | `wf:` | Cross-cutting weekly/project grouping | `wf:week7_course` |
| `privacy_scope` | `priv:` | Handling sensitivity reminders | `priv:home_only`, `priv:shareable` |
| `civic` | `civic:` | Public plaza & community tags | `civic:plaza` |

```mermaid
flowchart TD
    PIM["topic:pim"] --> PRIV["topic:privacy"]
    PIM --> WF["wf:week7_course"]
    ROLE["role:quiet_study"]
    MOOD1["mood:focused"]
    MOOD2["mood:foggy"]
    CIVIC["civic:plaza"]
```

## How the Context Stack Works (AND Intersection)

When you push tags onto your **Context Stack**, Meowdy Brain returns only items that match **every** active tag in the stack (strict `AND` intersection):

- Push `topic:pim` → shows all PIM notes, tasks, and references.
- Push `mood:focused` → narrows to PIM items suited for deep work.
- Push `role:quiet_study` → narrows further to deep-work PIM items you can do right now in a quiet space.

Under the hood, this preserves the exact intersection pattern already in Meowdy Brain v0 (`api/filter_notes.php` and `modules/tagfilter.php`):

```sql
SELECT i.id, i.title, i.content, i.created_at
FROM items i
JOIN item_tags it ON i.id = it.item_id
JOIN tags t       ON t.id = it.tag_id
WHERE t.name IN ('pim', 'focused')
GROUP BY i.id
HAVING COUNT(DISTINCT t.name) = 2;
```

## Tips for Keeping Tags Lightweight

- **Don't over-tag on capture.** Add 0–2 tags while capturing; let context grow organically.
- **Keep facets orthogonal.** Put *where* something can happen in `location_role`, *how it feels* in `mood`, and *what it's about* in `topic`—avoid redundant tags like `focused_library_pim`.
- **Share only safe facets.** Tags marked `is_shared = 1` (like `role:quiet_study` or `civic:plaza`) can safely be discussed with others without leaking personal notes or private routines.
