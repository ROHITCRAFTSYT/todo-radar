"""Scanner behavior: marker matching, tracked-file scope, binary skip."""
import pytest

from todo_radar import scanner


def by_path(todos):
    return {t.path: t for t in todos}


def test_finds_all_default_markers(repo):
    todos = scanner.scan_repo(str(repo.root))
    assert {(t.path, t.tag) for t in todos} == {
        ("app.py", "TODO"), ("legacy.py", "FIXME"), ("shiny.js", "HACK"),
    }


def test_extracts_assignee_and_text(repo):
    t = by_path(scanner.scan_repo(str(repo.root)))["app.py"]
    assert t.assignee == "alice"
    assert t.text == "support refunds"
    assert t.line == 2


def test_hyphenated_names_ignored(repo):
    # Found by dogfooding: the tool's own name matched \bTODO\b because
    # a hyphen is a regex word boundary.
    repo.write("meta.py", (
        "# todo-radar scans this file\n"
        "# see fixme-later.css for styling\n"
        "# TODO - but this dashed separator is a real marker\n"
    ))
    repo.commit("meta")
    todos = [t for t in scanner.scan_repo(str(repo.root)) if t.path == "meta.py"]
    assert [(t.line, t.tag) for t in todos] == [(3, "TODO")]
    assert todos[0].text == "but this dashed separator is a real marker"


def test_identifier_lookalikes_ignored(repo):
    # `todo_list` on app.py line 5 must not match (word boundary).
    todos = [t for t in scanner.scan_repo(str(repo.root)) if t.path == "app.py"]
    assert [t.line for t in todos] == [2]


def test_untracked_files_skipped(repo):
    paths = {t.path for t in scanner.scan_repo(str(repo.root))}
    assert "ignored.log" not in paths


def test_custom_tags(repo):
    repo.write("notes.py", "# OPTIMIZE: cache this\n")
    repo.commit("notes")
    todos = scanner.scan_repo(str(repo.root), tags=("OPTIMIZE",))
    assert [(t.path, t.tag) for t in todos] == [("notes.py", "OPTIMIZE")]


def test_include_prefix_filter(repo):
    repo.write("pkg/deep.py", "# TODO nested\n")
    repo.commit("nested")
    todos = scanner.scan_repo(str(repo.root), include=["pkg"])
    assert {t.path for t in todos} == {"pkg/deep.py"}


def test_binary_file_skipped(repo):
    (repo.root / "blob.bin").write_bytes(b"TODO\0binary")
    repo.git("add", "-f", "blob.bin")
    repo.commit("binary")
    assert "blob.bin" not in {t.path for t in scanner.scan_repo(str(repo.root))}


def test_non_repo_raises(tmp_path):
    with pytest.raises(scanner.ScanError):
        scanner.scan_repo(str(tmp_path / "nowhere"))


def test_empty_tags_rejected():
    with pytest.raises(ValueError):
        scanner.marker_pattern(())
