"""Rendering: ordering, summaries, and the three output formats."""
import json

from todo_radar import report
from todo_radar.scanner import Todo


def make(path, line, tag="TODO", age=None, author=None, text="do it"):
    return Todo(path=path, line=line, tag=tag, text=text,
                author=author, age_days=age)


TODOS = [
    make("new.py", 3, age=2, author="Rita"),
    make("old.py", 1, tag="FIXME", age=900, author="Oliver"),
    make("unblamed.py", 7, age=None),
]


def test_stalest_first_unblamed_last():
    ordered = report.sort_stalest_first(TODOS)
    assert [t.path for t in ordered] == ["old.py", "new.py", "unblamed.py"]


def test_summary_counts():
    s = report.summarize(TODOS)
    assert s["total"] == 3
    assert s["by_tag"] == {"TODO": 2, "FIXME": 1}
    assert s["by_author"] == {"Rita": 1, "Oliver": 1}
    assert s["oldest_days"] == 900


def test_table_contains_rows_and_summary():
    out = report.render_table(TODOS)
    assert "old.py:1" in out and "900d" in out and "Oliver" in out
    assert "3 marker(s), oldest 900d" in out


def test_table_empty():
    assert "Radar is clear" in report.render_table([])


def test_markdown_escapes_pipes():
    out = report.render_markdown([make("a.py", 1, text="a | b")])
    assert "a \\| b" in out
    assert out.splitlines()[0] == "# TODO Radar"


def test_json_roundtrip():
    obj = json.loads(report.render_json(TODOS))
    assert obj["summary"]["total"] == 3
    assert obj["todos"][0]["path"] == "old.py"
    assert obj["todos"][0]["age_days"] == 900
