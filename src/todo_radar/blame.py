"""Attribute markers to authors and dates via `git blame --porcelain`.

One blame invocation per file (not per line): porcelain output is parsed
once and the requested line numbers are picked out of it, which keeps large
repos fast.
"""
from __future__ import annotations

import subprocess
import time
from collections import defaultdict
from typing import Dict, Iterable, Optional, Tuple

from .scanner import Todo

_DAY = 86400


def _blame_file(repo: str, path: str) -> Dict[int, Tuple[str, int]]:
    """Map final line number -> (author, author-time epoch) for one file."""
    proc = subprocess.run(
        ["git", "-C", repo, "blame", "--porcelain", "--", path],
        capture_output=True,
    )
    if proc.returncode != 0:
        return {}
    result: Dict[int, Tuple[str, int]] = {}
    commit_meta: Dict[str, Dict[str, str]] = defaultdict(dict)
    current_sha: Optional[str] = None
    current_line: Optional[int] = None
    for raw in proc.stdout.decode("utf-8", errors="replace").splitlines():
        if raw.startswith("\t"):
            # content line: flush the pending (sha, final-line) pair
            if current_sha is not None and current_line is not None:
                meta = commit_meta[current_sha]
                author = meta.get("author", "?")
                try:
                    when = int(meta.get("author-time", "0"))
                except ValueError:
                    when = 0
                result[current_line] = (author, when)
            current_sha = current_line = None
            continue
        parts = raw.split()
        if current_sha is None and len(parts) >= 3 and len(parts[0]) == 40:
            current_sha = parts[0]
            try:
                current_line = int(parts[2])
            except ValueError:
                current_line = None
        elif current_sha is not None and " " in raw:
            key, _, value = raw.partition(" ")
            # author/author-time appear once per commit; later keys never clobber
            commit_meta[current_sha].setdefault(key, value)
    return result


def annotate(repo: str, todos: Iterable[Todo], now: Optional[float] = None) -> list[Todo]:
    """Fill author / author_time / age_days on each Todo, in place.

    Files are blamed once each. Lines git cannot attribute (e.g. uncommitted
    edits show the placeholder author) are left with blame fields as-is.
    """
    now = time.time() if now is None else now
    todos = list(todos)
    by_file: Dict[str, list[Todo]] = defaultdict(list)
    for t in todos:
        by_file[t.path].append(t)
    for path, items in by_file.items():
        lines = _blame_file(repo, path)
        for t in items:
            hit = lines.get(t.line)
            if not hit:
                continue
            t.author, t.author_time = hit
            if t.author_time:
                t.age_days = max(0, int((now - t.author_time) // _DAY))
    return todos
