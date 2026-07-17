"""todo-radar command-line interface.

Exit codes:
    0  success, no gate configured or gate passed
    1  unexpected runtime error
    2  target is not a git repository (or git is unavailable)
    3  gate tripped: stale or excess markers per --max-age-days / --max-count
"""
from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from . import __version__, blame, report, scanner

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NO_REPO = 2
EXIT_GATE = 3


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="todo-radar",
        description="Find every TODO/FIXME/HACK in a git repo, know who wrote "
                    "it and how stale it is, and gate CI on tech-debt age.",
    )
    ap.add_argument("path", nargs="?", default=".",
                    help="git repository to scan (default: .)")
    ap.add_argument("--tags", default=",".join(scanner.DEFAULT_TAGS),
                    help="comma-separated markers to look for "
                         f"(default: {','.join(scanner.DEFAULT_TAGS)})")
    ap.add_argument("--include", action="append", default=None, metavar="PREFIX",
                    help="only scan paths under this prefix (repeatable)")
    ap.add_argument("--format", choices=("table", "markdown", "json"),
                    default="table", help="output format (default: table)")
    ap.add_argument("--no-blame", action="store_true",
                    help="skip git blame (faster; no author/age columns)")
    ap.add_argument("--max-age-days", type=int, default=None, metavar="N",
                    help="exit 3 if any marker is older than N days")
    ap.add_argument("--max-count", type=int, default=None, metavar="N",
                    help="exit 3 if more than N markers exist")
    ap.add_argument("--version", action="version",
                    version=f"todo-radar {__version__}")
    return ap


def gate_failures(todos, max_age_days: Optional[int], max_count: Optional[int]) -> list[str]:
    """Human-readable reasons the gate should trip (empty list = pass)."""
    reasons = []
    if max_count is not None and len(todos) > max_count:
        reasons.append(f"{len(todos)} marker(s) exceed --max-count={max_count}")
    if max_age_days is not None:
        stale = [t for t in todos
                 if t.age_days is not None and t.age_days > max_age_days]
        if stale:
            worst = max(stale, key=lambda t: t.age_days)
            reasons.append(
                f"{len(stale)} marker(s) older than --max-age-days="
                f"{max_age_days} (worst: {worst.path}:{worst.line}, "
                f"{worst.age_days}d)"
            )
    return reasons


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    tags = tuple(t.strip() for t in args.tags.split(",") if t.strip())

    try:
        todos = scanner.scan_repo(args.path, tags=tags, include=args.include)
    except scanner.ScanError as e:
        print(str(e), file=sys.stderr)
        return EXIT_NO_REPO
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return EXIT_ERROR

    needs_blame = not args.no_blame or args.max_age_days is not None
    if needs_blame:
        todos = blame.annotate(args.path, todos)

    renderer = {"table": report.render_table,
                "markdown": report.render_markdown,
                "json": report.render_json}[args.format]
    print(renderer(todos))

    reasons = gate_failures(todos, args.max_age_days, args.max_count)
    if reasons:
        for reason in reasons:
            print(f"todo-radar gate: {reason}", file=sys.stderr)
        return EXIT_GATE
    return EXIT_OK


def entrypoint() -> None:  # console_scripts hook
    sys.exit(main())


if __name__ == "__main__":
    entrypoint()
