# todo-radar

> Every codebase accumulates `TODO`s. todo-radar tells you **who** wrote each one, **how long** it has been rotting, and **fails your CI** when tech debt gets too stale to ignore.

[![CI](https://github.com/ROHITCRAFTSYT/todo-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/ROHITCRAFTSYT/todo-radar/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)

`grep -rn TODO` tells you a marker exists. It does not tell you that it was written four years ago by someone who left the company, or that your "temporary" hack outlived three product launches. todo-radar joins the scan with `git blame`, so every marker comes back with an author, a date, and an age, and the stalest debt rises to the top.

- **Zero dependencies.** Pure Python standard library + the git you already have.
- **Respects your repo.** Only git-tracked files are scanned (`git ls-files`), so `.gitignore`, vendored trees, and build output are excluded for free. Binary files are sniffed and skipped.
- **Low false-positive matching.** Word-boundary rules that also treat `-` as part of a name, so `todo_list`, `method.todos`, and `todo-radar` itself never match, while `TODO:`, `TODO(alice):`, and `TODO - fix` all do.
- **CI gates built in.** Fail the pipeline when debt gets too old or too plentiful.

## Install

```bash
pip install git+https://github.com/ROHITCRAFTSYT/todo-radar
```

## Usage

```bash
todo-radar                       # scan the current repo, stalest first
todo-radar path/to/repo          # scan another repo
todo-radar --format markdown     # paste-ready MR comment
todo-radar --format json         # machine-readable, with a summary block
todo-radar --tags TODO,OPTIMIZE  # custom marker set
todo-radar --include src         # limit to a path prefix (repeatable)
todo-radar --no-blame            # skip attribution for a fast count
```

Example output:

```
Location        Tag    Age    Author       Text
--------------  -----  -----  -----------  ------------------------------
pay/refund.py:41  FIXME  1471d  Old Oliver   this predates the rewrite
api/v1.js:12      HACK   38d    Recent Rita  temporary until v2 API lands
app.py:2          TODO   3d     Recent Rita  support refunds

3 marker(s), oldest 1471d  |  FIXME: 1, HACK: 1, TODO: 1
```

## Gate your CI

Exit code **3** means the gate tripped; the report still prints first so the log shows why.

```bash
todo-radar --max-age-days 180    # no marker may be older than ~6 months
todo-radar --max-count 50        # keep total debt bounded
```

```yaml
# GitHub Actions
- run: pip install git+https://github.com/ROHITCRAFTSYT/todo-radar
- run: todo-radar . --max-age-days 180
```

```yaml
# GitLab CI
todo-gate:
  script:
    - pip install git+https://github.com/ROHITCRAFTSYT/todo-radar
    - todo-radar . --max-age-days 180
  allow_failure:
    exit_codes: [3]   # or drop this to hard-fail
```

This repo runs its own gate on every push (see the `dogfood` job in [ci.yml](.github/workflows/ci.yml)): no marker in todo-radar may grow older than 180 days.

Note: blame needs history. In CI, check out with full depth (`fetch-depth: 0` on GitHub Actions, `GIT_DEPTH: 0` on GitLab), or shallow clones will blame everything on the clone boundary.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | success; gate passed or no gate configured |
| 1 | unexpected runtime error |
| 2 | target is not a git repository (or git is unavailable) |
| 3 | gate tripped (`--max-age-days` / `--max-count`) |

## How it works

1. `git ls-files -z` enumerates tracked files; a NUL sniff drops binaries.
2. Each text file is scanned line by line for the marker pattern, capturing an optional `TAG(assignee):` assignee.
3. `git blame --porcelain` runs **once per file** with markers (not once per line); author and author-time are picked out of the porcelain stream.
4. Reports sort stalest-first; unattributable lines (e.g. uncommitted edits) sink to the bottom rather than pretending to be dated 1970.

## Development

```bash
pip install -e .[dev]
pytest
```

Tests build throwaway git repos with pinned commit dates, so age assertions are exact and the suite runs anywhere git does (Linux, macOS, Windows).

## License

[MIT](LICENSE)
