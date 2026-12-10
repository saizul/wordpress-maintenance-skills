import gzip
import json
import os
import tarfile
import time
import zipfile

from conftest import load_script, run_script

SKILL, SCRIPT = "backup-restore-drill", "backup_check.py"
bc = load_script(SKILL, SCRIPT)

GOOD_SQL = """-- MySQL dump
CREATE TABLE `x7k2_posts` (id int);
CREATE TABLE `x7k2_options` (id int);
CREATE TABLE `x7k2_users` (id int);
INSERT INTO `x7k2_posts` VALUES (1);
-- Dump completed on 2026-12-10  3:00:01
"""


def make_backups(root, sql=GOOD_SQL, with_config=True, age_hours=2, previous=2, prev_size=1):
    (root / "db").mkdir(parents=True)
    (root / "files").mkdir()
    now = time.time()
    for i in range(previous):
        p = root / "db" / f"old-{i}.sql.gz"
        with gzip.open(p, "wt") as fh:
            fh.write(GOOD_SQL + "".join(f"-- row {n * 7919 % 100003}\n" for n in range(prev_size)))
        os.utime(p, (now - 86400 * (i + 3), now - 86400 * (i + 3)))
    db = root / "db" / "new.sql.gz"
    with gzip.open(db, "wt") as fh:
        fh.write(sql)
    os.utime(db, (now - age_hours * 3600, now - age_hours * 3600))
    site = root / "site"
    (site / "wp-content" / "uploads").mkdir(parents=True)
    (site / "wp-content" / "uploads" / "a.jpg").write_text("x")
    if with_config:
        (site / "wp-config.php").write_text("<?php")
    with tarfile.open(root / "files" / "files.tar.gz", "w:gz") as t:
        t.add(site, arcname="htdocs")
    return root


def test_healthy(tmp_path):
    r = run_script(SKILL, SCRIPT, str(make_backups(tmp_path / "b")))
    assert r.returncode == 0, r.stdout
    assert "No problems found" in r.stdout and "3 generation(s)" in r.stdout


def test_cut_off_dump_and_missing_tables(tmp_path):
    root = make_backups(tmp_path / "b", sql="CREATE TABLE `wp_posts` (id int);\nINSERT INTO\n")
    r = run_script(SKILL, SCRIPT, str(root), "--json")
    data = json.loads(r.stdout)
    assert r.returncode == 1
    assert any("Dump completed" in p for p in data["problems"])
    assert any("options, users" in p for p in data["problems"])


def test_stale_and_shrinking(tmp_path):
    root = make_backups(tmp_path / "b", age_hours=50, prev_size=5000)
    data = json.loads(run_script(SKILL, SCRIPT, str(root), "--json").stdout)
    assert any("50 h old" in p for p in data["problems"])
    assert any("typical" in p for p in data["problems"])


def test_archive_without_config(tmp_path):
    root = make_backups(tmp_path / "b", with_config=False)
    r = run_script(SKILL, SCRIPT, str(root))
    assert r.returncode == 1 and "wp-config.php is not in the archive" in r.stdout
    assert run_script(SKILL, SCRIPT, str(root), "--no-config").returncode == 0


def test_zip_and_single_generation(tmp_path):
    root = tmp_path / "z"
    root.mkdir()
    with zipfile.ZipFile(root / "site.zip", "w") as z:
        z.writestr("wp-config.php", "<?php")
        z.writestr("wp-content/uploads/a.jpg", "x")
    (root / "db.sql").write_text(GOOD_SQL)
    r = bc.check(root, 26, 0.5, True, bc.dt.datetime.now())
    assert r["problems"] == [] and any("only one" in n for n in r["notes"])


def test_missing_and_broken(tmp_path):
    empty = tmp_path / "e"
    empty.mkdir()
    r = run_script(SKILL, SCRIPT, str(empty))
    assert r.returncode == 1 and "no database dump found" in r.stdout
    (empty / "bad.tar.gz").write_bytes(b"not a tar")
    (empty / "bad.sql.gz").write_bytes(b"not gzip")
    data = json.loads(run_script(SKILL, SCRIPT, str(empty), "--json").stdout)
    assert any("cannot read the archive" in p for p in data["problems"])
    assert any("cannot read the dump" in p for p in data["problems"])
    assert run_script(SKILL, SCRIPT, str(tmp_path / "nope")).returncode == 2
