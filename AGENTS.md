# AGENTS.md

Guidance for Codex CLI and other coding agents that use or work on this repository.

## Using the skills

The skills live in `skills/<name>/SKILL.md` and follow the Agent Skills format.

1. Pick the skill whose `description` matches the user's request:

   | Request is about | Skill |
   | --- | --- |
   | updating WordPress, plugins or themes; which updates are risky | `update-safety-check` |
   | something broke and no log names the plugin; plugin conflicts | `plugin-conflict-isolation` |
   | backups, restoring a site, migration safety | `backup-restore-drill` |
   | site down, 5xx or 52x errors, outage updates, post-mortems | `uptime-incident-runbook` |
   | PageSpeed, Core Web Vitals, LCP, INP, CLS, slow pages | `core-web-vitals-fixes` |
   | security audit, hardening, wp-config.php review | `security-hardening-review` |

2. Read that `SKILL.md` completely and follow its Workflow section in order.
3. Paths such as `scripts/x.py` and `references/y.md` are relative to the skill folder.
   `${CLAUDE_SKILL_DIR}` in the text means that folder.

## Safety rules (apply to every skill)

- The scripts are read-only. Commands that change a site (updates, activations,
  deactivations, restores, config edits, service restarts) are printed for the user; run them
  only after the user approves each one, and prefer a staging copy.
- Never paste or print database passwords, keys, salts or API keys. Ask the user to run
  checks on the server instead of sharing `wp-config.php`.
- Never restore a backup over production as a test; never delete backups.
- During an outage, only reversible mitigations without explicit approval of anything else.
- Do not claim a site is safe or unhacked; report what was checked.

## Working on this repository

```bash
pip install -r requirements-dev.txt
python tools/validate_skills.py
ruff check . && ruff format --check .
pytest
```

- Scripts: Python 3.10+ standard library only, `#!/usr/bin/env python3`, `argparse` with
  `--help`, `--json` for structured output, exit 0/1/2 (ok / findings / error).
- Every script needs tests in `tests/`. Use `example.com` and obviously fake values in fixtures.
