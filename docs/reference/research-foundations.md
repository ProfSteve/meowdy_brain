# Research Foundations & Traceability

This matrix traces every major design element in Meowdy Brain back to its source research and prototype origins.

| Concept in Meowdy Brain | Primary Source | Source Location / Details | Realized Artifact |
| --- | --- | --- | --- |
| **TIM / LIM / SIM Triad** | Lackey (2013) Dissertation | Ch. 6 (*Processing Framework*) | `ontology/meowdy_brain.yaml`, `docs/architecture/subsystems.md` |
| **Unified Tasks & Appointments** | Lackey (2013) Dissertation | Ch. 6 (*Tasks and Schedules*); Appendix (`Tasks` table) | `items` (`note`/`task`/`event`) in `schema/unified_schema.sql` |
| **Three Planning Horizons** | Parrila & Dash (1996); Lackey (2013) | Ch. 1, Ch. 4 (*Activity / Action / Operational*) | `plans`, `workflows`, `v_eligible_tasks` |
| **Task DAG Dependencies** | Lackey (2013) Dissertation | Ch. 6 & Appendix (`TaskDependency` table) | `item_dependencies` + `INV-TIM-01`/`02` |
| **Reusable Weekly Workflows** | Lackey (2013) Dissertation | Ch. 4 (*Workflows separate from tasks*) | `workflow_templates`, `workflow_template_steps`, `workflows` |
| **Plan Completion-Rate Evaluation** | Lackey (2013) Dissertation | Ch. 6 (*Plans* moving average cancellation threshold) | `plans.target_completion_rate`, `v_plan_health` |
| **`TaskClass ↔ LocationRole ↔ Place`** | Lackey (2013) Dissertation | Ch. 6, Ch. 9 (*Conclusion*), Appendix (`TaskClass`, `LocationClass`, `Locations`) | `task_classes`, `task_class_location_roles`, `location_roles`, `place_roles`, `places` |
| **Private `UserLocationClass`** | Lackey (2013) Dissertation | Appendix (*Physical Table structures*) | `user_place_roles` (`never_share_exact = 1`) |
| **Corridors > Precise GPS** | Lackey (2013) Dissertation | Ch. 9 (*Conclusion* — roles & corridors beat raw GPS) | `corridors` (`grid_cells_json`), Spatial Granularity Ladder |
| **Table 6-1 Processing Operators** | Lackey (2013) Dissertation | Ch. 6, Table 6-1 (`FindAvailableTasks`, `QueryLocation`, etc.) | `docs/data-model/views-and-operators.md` |
| **Privacy Domain Taxonomy** | `SocialNetworkLocationPrivacy.md` | *Privacy types of interest* (Physical, Location, Informational, Organizational) | `PrivacyDomain` enum, `items.privacy_domain`, `disclosure_policies.privacy_domain` |
| **Location Sensitivity Tiers** | `SocialNetworkLocationPrivacy.md` | Home (private/permanent), Work (semi-public/semi-permanent), Social (public/temporary), Current | `LocationSensitivity` enum, `user_place_roles.sensitivity_tier` |
| **Asymmetric/Symmetric Ties & Circles** | `SocialNetworkLocationPrivacy.md` | Twitter/Facebook/Buzz/ChatRoulette comparison | `contacts`, `circles`, `circle_members` |
| **Least-Private-Person & Non-Selective Nodes** | `SocialNetworkLocationPrivacy.md` | *General issues* | `allow_reshare = 0` default, non-self warning, `disclosure_log` |
| **Activity-Over-Location Disclosure** | Lackey (2013) Ch. 9 + Privacy Notes | Privacy vs. usefulness ("reveal a little to get a little") | `share_activity_instead_of_location = 1`, `v_safe_disclosures` |
| **Mood as Cognitive SIM State** | `meowdy_brain` v0 prototype | `schema.sql` (`moods`), `modules/set_mood.php` | `moods` (+ `energy_level`, `focus_level`), `state_snapshots` |
| **Tag Tree & Context Push (AND)** | `meowdy_brain` v0 prototype | `templates/index.html`, `api/filter_notes.php`, `modules/tagfilter.php` | `tags` (`facet`, `parent_id`), `item_tags`, `ContextStack` |
| **300m Civic Grid & 15m TTL** | `meowdy_place` & `meowdy_catalog` | Ecosystem README & repos | `grid_cell_id`, `plus_code`, `mobility_signals`, `civic_plaza` policy |
