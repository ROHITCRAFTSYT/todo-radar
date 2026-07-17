"""Shared fixture: a throwaway git repository with dated commits.

Commit dates are pinned via GIT_AUTHOR_DATE / GIT_COMMITTER_DATE so age
assertions are deterministic.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

SRC = str(Path(__file__).resolve().parent.parent / "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

OLD_DATE = "2020-01-01T12:00:00 +0000"
NEW_DATE = "2026-07-01T12:00:00 +0000"


class Repo:
    def __init__(self, root: Path):
        self.root = root

    def git(self, *args, date=None):
        env = dict(os.environ)
        env.setdefault("GIT_CONFIG_GLOBAL", os.devnull)  # isolate from user config
        if date:
            env["GIT_AUTHOR_DATE"] = date
            env["GIT_COMMITTER_DATE"] = date
        proc = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True, text=True, env=env,
        )
        assert proc.returncode == 0, proc.stderr
        return proc.stdout

    def write(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def commit(self, message, date=NEW_DATE, author="Recent Rita"):
        self.git("add", "-A")
        self.git(
            "-c", f"user.name={author}",
            "-c", f"user.email={author.split()[0].lower()}@example.com",
            "commit", "-m", message, date=date,
        )


@pytest.fixture
def repo(tmp_path):
    r = Repo(tmp_path)
    r.git("init", "-b", "main")
    r.git("config", "user.name", "Recent Rita")
    r.git("config", "user.email", "rita@example.com")

    r.write("app.py", (
        "def pay():\n"
        "    # TODO(alice): support refunds\n"
        "    return 1\n"
        "\n"
        "todo_list = []  # not a marker\n"
    ))
    r.write("legacy.py", "# FIXME this predates the rewrite\nX = 1\n")
    r.commit("old code", date=OLD_DATE, author="Old Oliver")

    r.write("shiny.js", "// HACK: temporary until v2 API lands\nlet x = 1;\n")
    r.write("clean.py", "print('nothing to see')\n")
    r.write("ignored.log", "TODO not tracked\n")
    r.write(".gitignore", "*.log\n")
    r.commit("new code", date=NEW_DATE, author="Recent Rita")
    return r
