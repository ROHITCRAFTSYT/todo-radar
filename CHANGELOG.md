# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0], 2026-07-17

Initial release.

### Added

- **Scanner**: find `TODO` / `FIXME` / `HACK` / `XXX` / `BUG` markers (configurable via `--tags`) across all git-tracked files, with `TODO(assignee):` capture, binary sniffing, and `--include` path-prefix filters. Word-boundary matching treats `-` as part of a name, so `todo_list` and `todo-radar` never false-positive.
- **Blame attribution**: one `git blame --porcelain` pass per file maps every marker to its author, commit date, and age in days; uncommitted lines stay unattributed instead of being dated to 1970.
- **Reports**: terminal table, Markdown (MR-comment ready), and JSON with a summary block (totals, per-tag, per-author, oldest age), always sorted stalest-first.
- **CI gates**: `--max-age-days N` and `--max-count N` exit with code 3 and name the worst offender; the age gate forces blame on even under `--no-blame`.
- **CI**: GitHub Actions matrix (Ubuntu + Windows, Python 3.9/3.12) plus a dogfood job that gates this repo on its own 180-day debt limit.
