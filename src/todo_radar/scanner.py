"""Locate TODO-style markers in a repository's tracked files.

Only git-tracked files are scanned (via `git ls-files`), so .gitignore rules,
vendored trees, and build output are respected for free. Binary files are
skipped by a NUL-byte sniff of the first 8 KiB.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, Optional, Sequence

DEFAULT_TAGS: Sequence[str] = ("TODO", "FIXME", "HACK", "XXX", "BUG")

_SNIFF_BYTES = 8192


class ScanError(RuntimeError):
    """Raised when the target is not scannable (e.g. not a git repo)."""


@dataclass
class Todo:
    """One marker occurrence. Blame fields are filled in by todo_radar.blame."""

    path: str            # repo-relative, forward slashes
    line: int            # 1-based
    tag: str             # normalized upper-case marker, e.g. "TODO"
    text: str            # comment text after the marker
    assignee: Optional[str] = None   # from TODO(alice): ...
    author: Optional[str] = None     # git blame author name
    author_time: Optional[int] = None  # unix epoch of the blamed commit
    age_days: Optional[int] = None
    extra: dict = field(default_factory=dict)


def marker_pattern(tags: Sequence[str] = DEFAULT_TAGS) -> re.Pattern:
    """Regex matching `TAG`, `TAG:`, `TAG(assignee):` (case-insensitive).

    Plain `\\b` treats `-` as a boundary, so hyphenated names like
    `todo-radar` or `fixme-later.css` would false-positive; the lookarounds
    exclude both `_`/alnum AND `-` on either side. A trailing `- ` separator
    (`TODO - fix`) still matches because the hyphen there is followed by
    whitespace.
    """
    if not tags:
        raise ValueError("at least one tag is required")
    alt = "|".join(re.escape(t) for t in tags)
    return re.compile(
        r"(?<![\w-])(?P<tag>%s)(?![\w-])"
        r"(?:\((?P<assignee>[^)]{1,64})\))?\s*[:\-]?\s*(?P<text>.*)" % alt,
        re.IGNORECASE,
    )


def tracked_files(repo: str) -> list[str]:
    """Repo-relative paths of all tracked files, or raise ScanError."""
    proc = subprocess.run(
        ["git", "-C", repo, "ls-files", "-z"],
        capture_output=True,
    )
    if proc.returncode != 0:
        raise ScanError(
            f"not a git repository (or git failed): {repo}\n"
            f"{proc.stderr.decode(errors='replace').strip()}"
        )
    return [p for p in proc.stdout.decode("utf-8", errors="replace").split("\0") if p]


def _is_binary(path: Path) -> bool:
    try:
        with open(path, "rb") as fh:
            return b"\0" in fh.read(_SNIFF_BYTES)
    except OSError:
        return True  # unreadable: treat as unscannable


def scan_file(repo: str, rel_path: str, pattern: re.Pattern) -> Iterator[Todo]:
    """Yield every marker in one file, in line order."""
    path = Path(repo) / rel_path
    if not path.is_file() or _is_binary(path):
        return
    with open(path, encoding="utf-8", errors="replace") as fh:
        for lineno, line in enumerate(fh, start=1):
            m = pattern.search(line)
            if not m:
                continue
            yield Todo(
                path=rel_path.replace("\\", "/"),
                line=lineno,
                tag=m.group("tag").upper(),
                text=m.group("text").strip().rstrip("*/ ").strip(),
                assignee=(m.group("assignee") or None),
            )


def scan_repo(
    repo: str = ".",
    tags: Sequence[str] = DEFAULT_TAGS,
    include: Optional[Iterable[str]] = None,
) -> list[Todo]:
    """Scan every tracked file; `include` optionally restricts to path prefixes."""
    pattern = marker_pattern(tags)
    prefixes = tuple(p.replace("\\", "/").rstrip("/") for p in include) if include else None
    todos: list[Todo] = []
    for rel in tracked_files(repo):
        norm = rel.replace("\\", "/")
        if prefixes and not any(
            norm == p or norm.startswith(p + "/") for p in prefixes
        ):
            continue
        todos.extend(scan_file(repo, rel, pattern))
    return todos
