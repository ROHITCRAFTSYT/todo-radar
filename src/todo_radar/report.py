"""Render scanned markers as a terminal table, Markdown, or JSON."""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict
from typing import Iterable, Optional

from .scanner import Todo


def sort_stalest_first(todos: Iterable[Todo]) -> list[Todo]:
    """Oldest debt first; unattributed (unblamed) items sink to the bottom."""
    return sorted(
        todos,
        key=lambda t: (-(t.age_days if t.age_days is not None else -1),
                       t.path, t.line),
    )


def summarize(todos: list[Todo]) -> dict:
    ages = [t.age_days for t in todos if t.age_days is not None]
    return {
        "total": len(todos),
        "by_tag": dict(Counter(t.tag for t in todos)),
        "by_author": dict(Counter(t.author for t in todos if t.author)),
        "oldest_days": max(ages) if ages else None,
    }


def _age(t: Todo) -> str:
    return "?" if t.age_days is None else f"{t.age_days}d"


def _who(t: Todo) -> str:
    return t.author or "?"


def render_table(todos: list[Todo]) -> str:
    """Plain-text table for terminals, stalest first."""
    todos = sort_stalest_first(todos)
    if not todos:
        return "No markers found. Radar is clear."
    rows = [(f"{t.path}:{t.line}", t.tag, _age(t), _who(t), t.text or "")
            for t in todos]
    headers = ("Location", "Tag", "Age", "Author", "Text")
    widths = [max(len(headers[i]), *(len(r[i]) for r in rows))
              for i in range(len(headers))]
    fmt = "  ".join("{:<%d}" % w for w in widths)
    lines = [fmt.format(*headers), fmt.format(*("-" * w for w in widths))]
    lines += [fmt.format(*r) for r in rows]
    s = summarize(todos)
    lines.append("")
    lines.append(
        f"{s['total']} marker(s)"
        + (f", oldest {s['oldest_days']}d" if s["oldest_days"] is not None else "")
        + "  |  " + ", ".join(f"{tag}: {n}" for tag, n in sorted(s["by_tag"].items()))
    )
    return "\n".join(lines)


def render_markdown(todos: list[Todo], repo_label: Optional[str] = None) -> str:
    """Markdown report suitable for an MR comment or docs page."""
    todos = sort_stalest_first(todos)
    s = summarize(todos)
    title = "# TODO Radar" + (f": `{repo_label}`" if repo_label else "")
    out = [title, ""]
    if not todos:
        out.append("No markers found. Radar is clear.")
        return "\n".join(out)
    out.append(
        f"**{s['total']} marker(s)**"
        + (f", oldest **{s['oldest_days']} days**" if s["oldest_days"] is not None else "")
        + ": " + ", ".join(f"{tag} x{n}" for tag, n in sorted(s["by_tag"].items()))
    )
    out += ["", "| Location | Tag | Age | Author | Text |",
            "|----------|-----|-----|--------|------|"]
    for t in todos:
        text = (t.text or "").replace("|", "\\|")
        out.append(f"| `{t.path}:{t.line}` | {t.tag} | {_age(t)} "
                   f"| {_who(t)} | {text} |")
    return "\n".join(out)


def render_json(todos: list[Todo]) -> str:
    todos = sort_stalest_first(todos)
    return json.dumps(
        {"summary": summarize(todos), "todos": [asdict(t) for t in todos]},
        indent=2,
    )
