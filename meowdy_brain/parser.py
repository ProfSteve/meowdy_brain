"""Optional inline shorthand parser for Meowdy Brain 1-box capture.

Plain prose is always preserved cleanly as a note in ``inbox`` status.
Optional inline tokens enable low-friction structuring during capture:
  - ``task:``, ``event:``, or ``note:`` leading prefix
  - ``#tag`` or ``#facet:name`` (e.g. ``#topic:pim``, ``#mood:focused``)
  - ``@role`` or ``@role:code`` (e.g. ``@grocery``, ``@role:quiet_study``)
  - ``~15m`` / ``~2h`` / ``~1.5h`` estimated duration (infers task)
  - ``!1`` .. ``!5`` priority (1 = highest, 5 = lowest; infers task)
  - ``+wf:slug`` workflow match hint
"""

from __future__ import annotations

import re
from typing import Any

VALID_FACETS = {
    "topic",
    "location_role",
    "task_class",
    "mood",
    "workflow",
    "privacy_scope",
    "civic",
}

FACET_ALIASES = {
    "role": "location_role",
    "class": "task_class",
    "wf": "workflow",
    "priv": "privacy_scope",
}

_PREFIX_RE = re.compile(r"^\s*(note|task|event)\s*:\s*", re.IGNORECASE)
_TOKEN_RE = re.compile(
    r"(?P<tag>#(?:[a-zA-Z_][\w-]*:)?[a-zA-Z0-9][\w-]*)"
    r"|(?P<role>@(?:role:)?[a-zA-Z0-9][\w-]*)"
    r"|(?P<dur>~(?P<dur_val>\d+(?:\.\d+)?)(?P<dur_unit>[mhMH]))"
    r"|(?P<prio>!(?P<prio_val>[1-5]))(?=\s|$)"
    r"|(?P<wf>\+wf:(?P<wf_val>[a-zA-Z0-9][\w-]*))"
)


def _normalize_facet(raw_facet: str) -> str:
    lowered = raw_facet.strip().lower()
    mapped = FACET_ALIASES.get(lowered, lowered)
    return mapped if mapped in VALID_FACETS else "topic"


def _derive_title(text: str, max_len: int = 72) -> str | None:
    stripped = text.strip()
    if not stripped:
        return None
    first_line = stripped.splitlines()[0].strip()
    if len(first_line) <= max_len:
        return first_line
    cut = first_line[: max_len - 1].rsplit(" ", 1)[0].strip()
    return (cut or first_line[: max_len - 1]) + "…"


def parse_capture(raw_text: str) -> dict[str, Any]:
    """Parse optional inline shorthand tokens out of a 1-box capture string."""
    text = (raw_text or "").strip()
    explicit_type: str | None = None

    prefix_match = _PREFIX_RE.match(text)
    if prefix_match:
        explicit_type = prefix_match.group(1).lower()
        text = text[prefix_match.end() :].strip()

    tags: list[dict[str, str]] = []
    seen_tags: set[tuple[str, str]] = set()
    role_hints: list[str] = []
    workflow_hint: str | None = None
    est_duration_min: int | None = None
    priority: int | None = None
    tokens_found: list[str] = []

    if prefix_match:
        tokens_found.append(f"{explicit_type}:")

    def _add_tag(facet: str, name: str) -> None:
        key = (facet, name.lower())
        if key not in seen_tags:
            seen_tags.add(key)
            tags.append({"facet": facet, "name": name.lower()})

    def _replace_token(match: re.Match[str]) -> str:
        nonlocal est_duration_min, priority, workflow_hint

        # Avoid stripping URL fragments like https://example.com#section
        start = match.start()
        if start > 0 and not text[start - 1].isspace():
            return match.group(0)

        if match.group("tag"):
            raw = match.group("tag")[1:]
            tokens_found.append(match.group("tag"))
            if ":" in raw:
                facet_part, name_part = raw.split(":", 1)
                facet = _normalize_facet(facet_part)
                name = name_part.strip()
            else:
                facet = "topic"
                name = raw.strip()
            if name:
                _add_tag(facet, name)
            return ""

        if match.group("role"):
            raw = match.group("role")[1:]
            tokens_found.append(match.group("role"))
            if raw.lower().startswith("role:"):
                role_code = raw.split(":", 1)[1].strip().lower()
            else:
                role_code = raw.strip().lower()
            if role_code:
                if role_code not in role_hints:
                    role_hints.append(role_code)
                _add_tag("location_role", role_code)
            return ""

        if match.group("dur"):
            tokens_found.append(match.group("dur"))
            val = float(match.group("dur_val"))
            unit = match.group("dur_unit").lower()
            minutes = int(round(val * 60)) if unit == "h" else int(round(val))
            if minutes > 0:
                est_duration_min = minutes
            return ""

        if match.group("prio"):
            tokens_found.append(match.group("prio"))
            priority = int(match.group("prio_val"))
            return ""

        if match.group("wf"):
            tokens_found.append(match.group("wf"))
            wf_slug = match.group("wf_val").strip().lower()
            if wf_slug:
                workflow_hint = wf_slug
                _add_tag("workflow", wf_slug)
            return ""

        return match.group(0)

    cleaned = _TOKEN_RE.sub(_replace_token, text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    final_content = cleaned if cleaned else raw_text.strip()

    # Determine item_type: explicit prefix wins; otherwise task shorthand promotes to task
    if explicit_type:
        item_type = explicit_type
    elif est_duration_min is not None or priority is not None or role_hints or workflow_hint:
        item_type = "task"
    else:
        item_type = "note"

    return {
        "item_type": item_type,
        "title": _derive_title(final_content),
        "content": final_content,
        "clean_text": final_content,
        "est_duration_min": est_duration_min,
        "priority": priority if priority is not None else 3,
        "tags": tags,
        "location_role_hints": role_hints,
        "workflow_hint": workflow_hint,
        "tokens_found": tokens_found,
    }
