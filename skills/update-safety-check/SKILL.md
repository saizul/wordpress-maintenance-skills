---
name: update-safety-check
description: Plan WordPress core, plugin and theme updates so they do not break a live site. Reads the JSON output of wp plugin list, wp theme list and wp core check-update with a script that classifies each pending update as patch, minor or major, raises the risk for e-commerce, page builder, membership, multilingual, cache, security, forms and SEO plugins and for the active theme, and orders the updates into small batches with the exact WP-CLI commands, plus a backup, staging and smoke-test checklist. Use when the user asks to update WordPress or plugins safely, asks which updates are risky, has many pending updates, or a client site needs monthly maintenance.
license: MIT
compatibility: Python 3.10+ standard library only. Needs WP-CLI output (or wp-admin data) from the site. Read-only.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Update safety check

Most broken WordPress sites after an update were updated all at once, without a backup,
during busy hours. This skill turns the pending update list into an ordered plan the user
runs batch by batch. It never runs updates itself unless the user asks for each batch.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Update all plugins on this site", "is it safe to update WooCommerce/Elementor?"
- "There are 23 updates pending", "monthly maintenance for a client site"
- A WordPress major release is out and the user asks whether to update now

## When not to use

- The site is already broken after an update: `plugin-conflict-isolation`
- Setting up or checking backups: `backup-restore-drill`
- Security review of the configuration: `security-hardening-review`

## Workflow

1. **Collect the state** (ask the user to run these or run them with permission over SSH):
   ```bash
   wp core version
   wp plugin list --format=json > plugins.json
   wp theme list --format=json > themes.json
   wp core check-update --format=json > core.json
   ```
   No WP-CLI? Ask for a screenshot or copy of the Dashboard > Updates page and build the
   same JSON by hand (name, status, version, update_version, update).
2. **Build the plan.**
   ```bash
   python3 scripts/update_plan.py --plugins plugins.json --themes themes.json \
     --core core.json --core-version 6.8.3
   ```
   Exit code 1 means at least one high-risk update.
3. **Read the changelogs** of every major and high-risk update. Look for "breaking",
   "requires PHP", "database update", removed features and new minimum WordPress versions.
4. **Check the safety net** with the user, using
   [references/update-checklist.md](references/update-checklist.md): fresh off-site backup,
   staging for high-risk items, a quiet hour, the smoke-test list for this site.
5. **Run batch by batch** only with the user's go-ahead for each batch. After each batch run
   the smoke tests and check the error log; stop at the first problem and roll back that item.
6. **Report** what was updated, what was skipped and why, and anything to watch.

## Output

```text
| Batch | Type | Name | From | To | Change | Risk | Why |
|---:|---|---|---|---|---|---|---|
| 1 | plugin | classic-editor | 1.6.6 | 1.6.7 | patch | low | - |
| 1 | plugin | old-slider | 3.0.0 | 4.0.0 | major | low | inactive: update or delete it |
| 2 | plugin | gallery-grid | 2.1.0 | 2.2.0 | minor | medium | - |
| 3 | plugin | contact-forms-lite | 5.9.8 | 5.10.0 | minor | high | type: forms with stored entries |
| 4 | plugin | shop-checkout-pro | 8.9.3 | 9.0.0 | major | high | type: e-commerce or payments |
| 5 | core | wordpress | 6.8.3 | 6.9.1 | major | high | major WordPress release: test the editor, checkout and forms on staging first |

High risk (3): contact-forms-lite, shop-checkout-pro, wordpress. Take a fresh backup and update these on staging first.
```

Then a short summary: what to update now, what needs staging, what to remove (inactive plugins).
