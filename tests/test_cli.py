"""End-to-end CLI runs against the dated-commit fixture repo."""
import json

from todo_radar import cli


def run(capsys, *argv):
    code = cli.main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_default_table_run(repo, capsys):
    code, out, err = run(capsys, str(repo.root))
    assert code == cli.EXIT_OK
    assert "app.py:2" in out and "legacy.py:1" in out and "shiny.js:1" in out
    assert "Old Oliver" in out  # blame ran by default


def test_json_format(repo, capsys):
    code, out, _ = run(capsys, str(repo.root), "--format", "json")
    assert code == cli.EXIT_OK
    obj = json.loads(out)
    assert obj["summary"]["total"] == 3
    assert obj["summary"]["by_author"]["Old Oliver"] == 2


def test_no_blame_skips_authors(repo, capsys):
    code, out, _ = run(capsys, str(repo.root), "--no-blame")
    assert code == cli.EXIT_OK
    assert "Old Oliver" not in out


def test_max_age_gate_trips_on_old_debt(repo, capsys):
    code, _, err = run(capsys, str(repo.root), "--max-age-days", "365")
    assert code == cli.EXIT_GATE
    assert "older than --max-age-days=365" in err
    assert "legacy.py:1" in err or "app.py:2" in err  # worst offender named


def test_max_age_gate_passes_when_fresh_enough(repo, capsys):
    code, _, err = run(capsys, str(repo.root), "--max-age-days", "999999")
    assert code == cli.EXIT_OK
    assert err == ""


def test_max_count_gate(repo, capsys):
    code, _, err = run(capsys, str(repo.root), "--max-count", "2")
    assert code == cli.EXIT_GATE
    assert "exceed --max-count=2" in err


def test_gate_forces_blame_despite_no_blame_flag(repo, capsys):
    code, _, _ = run(capsys, str(repo.root), "--no-blame",
                     "--max-age-days", "365")
    assert code == cli.EXIT_GATE


def test_custom_tags_flag(repo, capsys):
    code, out, _ = run(capsys, str(repo.root), "--tags", "HACK")
    assert code == cli.EXIT_OK
    assert "shiny.js:1" in out and "legacy.py" not in out


def test_not_a_repo_exit_code(tmp_path, capsys):
    # A nonexistent path, not just an empty dir: an empty dir may still
    # resolve to an enclosing repository (e.g. a stray repo at the drive
    # root), which is git's own upward-search semantics.
    code, _, err = run(capsys, str(tmp_path / "nowhere"))
    assert code == cli.EXIT_NO_REPO
    assert "not a git repository" in err
