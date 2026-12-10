#!/usr/bin/env python3
"""Check that WordPress backups exist, are recent, complete and readable.

Looks at a backup folder (local disk or a mounted/rsynced copy of the remote storage) and
checks the newest database dump and files archive:

- age of the newest backup against --max-age-hours
- size compared with the previous backups (a sudden drop often means a failed or partial dump)
- database dump: gzip integrity, ends with mysqldump's "-- Dump completed" line, contains
  CREATE TABLE statements for the core tables (posts, options, users) with any table prefix
- files archive (.tar, .tar.gz, .tgz, .zip): readable, contains wp-config.php (unless
  --no-config is given) and wp-content/uploads

Read-only. It does not restore anything; restore drills happen on a staging server.

    python3 backup_check.py /backups/example.com --max-age-hours 26

Exit codes: 0 = healthy, 1 = problems found, 2 = error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path

DB_SUFFIXES = (".sql", ".sql.gz")
FILE_SUFFIXES = (".tar", ".tar.gz", ".tgz", ".zip")
CORE_TABLES = ("posts", "options", "users")


def kind(path: Path) -> str:
    name = path.name.lower()
    if name.endswith(DB_SUFFIXES):
        return "db"
    if name.endswith(FILE_SUFFIXES):
        return "files"
    return ""


def read_tail_and_tables(path: Path) -> tuple[str, set[str]]:
    opener = gzip.open if path.name.endswith(".gz") else open
    tables: set[str] = set()
    tail = ""
    with opener(path, "rt", encoding="utf-8", errors="replace") as fh:  # type: ignore[operator]
        for line in fh:
            m = re.match(r"CREATE TABLE `?([\w$]+)`?", line)
            if m:
                tables.add(m.group(1))
            if line.strip():
                tail = line.strip()
    return tail, tables


def archive_names(path: Path) -> list[str]:
    if path.name.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad:
                raise ValueError(f"corrupt member {bad}")
            return z.namelist()
    with tarfile.open(path) as t:
        return t.getnames()


def check_db(path: Path) -> list[str]:
    problems = []
    try:
        tail, tables = read_tail_and_tables(path)
    except (OSError, EOFError, gzip.BadGzipFile) as exc:
        return [f"{path.name}: cannot read the dump ({exc})"]
    if not tail.startswith("-- Dump completed"):
        problems.append(f"{path.name}: does not end with '-- Dump completed' (dump may be cut off)")
    missing = [t for t in CORE_TABLES if not any(name.endswith("_" + t) or name == t for name in tables)]
    if missing:
        problems.append(f"{path.name}: no CREATE TABLE for {', '.join(missing)}")
    return problems


def check_files(path: Path, need_config: bool) -> list[str]:
    try:
        names = archive_names(path)
    except (OSError, EOFError, tarfile.TarError, zipfile.BadZipFile, ValueError) as exc:
        return [f"{path.name}: cannot read the archive ({exc})"]
    problems = []
    if need_config and not any(n.rstrip("/").endswith("wp-config.php") for n in names):
        problems.append(f"{path.name}: wp-config.php is not in the archive")
    if not any("wp-content/uploads" in n for n in names):
        problems.append(f"{path.name}: wp-content/uploads is not in the archive")
    return problems


def check(folder: Path, max_age_hours: float, drop_ratio: float, need_config: bool, now: dt.datetime) -> dict:
    files = sorted((p for p in folder.rglob("*") if p.is_file() and kind(p)), key=lambda p: p.stat().st_mtime)
    report: dict = {"folder": str(folder), "checked": {}, "problems": [], "notes": []}
    for k in ("db", "files"):
        group = [p for p in files if kind(p) == k]
        if not group:
            report["problems"].append(f"no {'database dump' if k == 'db' else 'files archive'} found")
            continue
        newest = group[-1]
        mtime = dt.datetime.fromtimestamp(newest.stat().st_mtime)
        age = (now - mtime).total_seconds() / 3600
        size = newest.stat().st_size
        report["checked"][k] = {
            "file": str(newest.relative_to(folder)),
            "modified": mtime.isoformat(sep=" ", timespec="minutes"),
            "age_hours": round(age, 1),
            "size_bytes": size,
            "count": len(group),
        }
        if age > max_age_hours:
            report["problems"].append(f"newest {k} backup is {age:.0f} h old (limit {max_age_hours:g} h)")
        previous = [p.stat().st_size for p in group[:-1][-5:]]
        if previous:
            typical = sorted(previous)[len(previous) // 2]
            if typical and size < typical * drop_ratio:
                report["problems"].append(
                    f"{newest.name} is {size} bytes, under {drop_ratio:.0%} of the typical {typical} bytes"
                )
        else:
            report["notes"].append(f"only one {k} backup: keep several generations (e.g. 7 daily, 4 weekly)")
        report["problems"] += check_db(newest) if k == "db" else check_files(newest, need_config)
    return report


def render(r: dict) -> str:
    lines = [f"Backups in {r['folder']}"]
    for k, c in r["checked"].items():
        lines.append(
            f"  {k:5} {c['file']}  {c['modified']}  ({c['age_hours']} h old, {c['size_bytes']} bytes, "
            f"{c['count']} generation(s))"
        )
    if r["problems"]:
        lines.append("Problems:")
        lines += [f"  - {p}" for p in r["problems"]]
    else:
        lines.append("No problems found. A backup is only proven by a restore: run the drill on staging.")
    if r["notes"]:
        lines.append("Notes:")
        lines += [f"  - {n}" for n in r["notes"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("folder", help="backup folder (searched recursively)")
    p.add_argument("--max-age-hours", type=float, default=26, help="newest backup must be younger (default 26)")
    p.add_argument("--drop-ratio", type=float, default=0.5, help="flag a backup smaller than this share of typical")
    p.add_argument("--no-config", action="store_true", help="wp-config.php is backed up separately on purpose")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"error: {folder} is not a folder", file=sys.stderr)
        return 2
    r = check(folder, args.max_age_hours, args.drop_ratio, not args.no_config, dt.datetime.now())
    print(json.dumps(r, indent=2) if args.json else render(r))
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
