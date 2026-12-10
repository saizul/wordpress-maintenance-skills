---
name: backup-restore-drill
description: Check that WordPress backups really work and practise a restore. A script inspects a backup folder and verifies the newest database dump and files archive (age, size drop against earlier backups, gzip integrity, the mysqldump completion line, core tables with any prefix, wp-config.php and wp-content/uploads inside the archive), and a reference gives a step-by-step restore drill on staging with search-replace and verification, plus 3-2-1 retention rules. Use when the user asks if backups are working, wants to set up or audit backups, plans a migration, asks how to restore a WordPress site, or before risky updates.
license: MIT
compatibility: Python 3.10+ standard library only. Reads a local or mounted backup folder. Read-only.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Backup and restore drill

A backup nobody has restored is a hope, not a backup. This skill checks the files that
exist and walks the user through restoring them somewhere safe.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Are my backups working?", "audit the backups for this client"
- "How do I restore my WordPress site?", "test a restore"
- Before a migration, a major update or a redesign

## When not to use

- Choosing which updates to run: `update-safety-check`
- The site is hacked: preserve evidence first, then see `security-hardening-review`
- Restoring over a live production site without a fresh backup of its current state: stop and ask

## Workflow

1. **Find the backups.** Where are they stored (server folder, S3/Drive via rclone, host
   panel), how often, how many generations, who can delete them? Off-site copies must not
   be deletable with the web server's credentials.
2. **Check the newest backups.**
   ```bash
   python3 scripts/backup_check.py /backups/example.com --max-age-hours 26
   python3 scripts/backup_check.py /mnt/offsite/example.com --json
   ```
   For remote storage, download or mount a copy first. Exit code 1 means problems.
3. **Explain each problem** in plain words: stale, shrinking, cut-off dump, missing uploads,
   only one generation.
4. **Run the restore drill** on staging with
   [references/restore-drill.md](references/restore-drill.md). Time each step; that is the
   real recovery time. Never restore over production as a test.
5. **Recommend** fixes: schedule, retention (for example 7 daily, 4 weekly, 3 monthly),
   off-site and encrypted copies, monitoring that alerts when a backup is missing.

## Output

```text
Backups in example.com
  db    db/example-2026-12-10.sql.gz  2026-12-10 07:28  (5.0 h old, 18576 bytes, 7 generation(s))
  files files/example-2026-12-10.tar.gz  2026-12-10 07:38  (4.8 h old, 437 bytes, 1 generation(s))
Problems:
  - example-2026-12-10.sql.gz is 18576 bytes, under 50% of the typical 121831 bytes
  - example-2026-12-10.sql.gz: does not end with '-- Dump completed' (dump may be cut off)
Notes:
  - only one files backup: keep several generations (e.g. 7 daily, 4 weekly)
```

Then: what to fix, and the date of the last successful restore drill (or "never").
