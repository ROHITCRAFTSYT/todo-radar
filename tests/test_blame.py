"""Blame attribution: authors, dates, and age math against pinned commits."""
import calendar

from todo_radar import blame, scanner

# Epochs matching conftest's pinned commit dates.
OLD_EPOCH = calendar.timegm((2020, 1, 1, 12, 0, 0))
NEW_EPOCH = calendar.timegm((2026, 7, 1, 12, 0, 0))
NOW = NEW_EPOCH + 10 * 86400  # ten days after the newest commit


def annotated(repo):
    todos = scanner.scan_repo(str(repo.root))
    return {t.path: t for t in blame.annotate(str(repo.root), todos, now=NOW)}


def test_authors_attributed(repo):
    todos = annotated(repo)
    assert todos["legacy.py"].author == "Old Oliver"
    assert todos["shiny.js"].author == "Recent Rita"


def test_author_time_matches_commit_date(repo):
    todos = annotated(repo)
    assert todos["legacy.py"].author_time == OLD_EPOCH
    assert todos["shiny.js"].author_time == NEW_EPOCH


def test_age_days_computed(repo):
    todos = annotated(repo)
    assert todos["shiny.js"].age_days == 10
    # The old marker is ~6.5 years old; assert the exact day count.
    assert todos["legacy.py"].age_days == (NOW - OLD_EPOCH) // 86400


def test_uncommitted_line_left_unattributed(repo):
    repo.write("fresh.py", "# TODO uncommitted, no blame data\n")
    repo.git("add", "fresh.py")  # staged but never committed
    todos = scanner.scan_repo(str(repo.root))
    result = {t.path: t for t in blame.annotate(str(repo.root), todos, now=NOW)}
    fresh = result["fresh.py"]
    # git blames uncommitted lines to the zero-sha placeholder "Not Committed
    # Yet" / "External file" depending on version; either way age must not
    # pretend to be meaningful history from 1970.
    assert fresh.age_days is None or fresh.author_time != 0


def test_blame_missing_file_is_noop(repo):
    t = scanner.Todo(path="ghost.py", line=1, tag="TODO", text="x")
    result = blame.annotate(str(repo.root), [t], now=NOW)
    assert result[0].author is None
