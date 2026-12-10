---
name: plugin-conflict-isolation
description: Find which WordPress plugin causes a bug, error or broken layout by binary search instead of deactivating plugins one by one. A script keeps a small state file and prints the exact wp plugin activate and deactivate commands for each round, so 30 plugins take about 5 rounds; the user tests and answers good or bad. Covers reproducing the bug first, staging or troubleshooting-mode isolation, the theme and mu-plugins, cache clearing between rounds and a bug report for the plugin author. Use when the user says something broke after installing or updating plugins, a feature stopped working, there is a plugin conflict, a white screen or critical error with no clear culprit, or asks which plugin is slowing down or breaking the site.
license: MIT
compatibility: Python 3.10+ standard library only. Needs WP-CLI on a staging copy (or the user running the printed commands). Writes only its state file.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Plugin conflict isolation

Deactivating plugins one at a time on a live site is slow and takes features away from
visitors. Halving the list on a staging copy finds the culprit in a handful of rounds.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Something broke after updating plugins", "checkout stopped working", "layout is broken"
- "Which plugin causes this error?", "plugin conflict"
- A critical error where the log does not name a plugin

## When not to use

- The error log already names the plugin: deactivate that one (the log is faster)
- Planning updates before anything breaks: `update-safety-check`
- The whole site is down and visitors are affected: start with `uptime-incident-runbook`

## Workflow

1. **Write the test down.** URL, user role, steps and what "broken" looks like. Confirm the
   bug still happens with caches cleared.
2. **Choose where to test** using [references/isolation-methods.md](references/isolation-methods.md).
   Default: a staging copy. Never bisect on a live shop without the user's explicit OK.
3. **Rule out the theme** first if it is cheap: switch to a default theme on staging and test.
4. **Start the bisect.**
   ```bash
   wp plugin list --status=active --field=name > active.txt
   python3 scripts/plugin_bisect.py start active.txt --keep woocommerce
   ```
   `--keep` lists plugins the test itself needs (for a checkout bug, the shop plugin).
5. **Each round:** run the printed commands, clear caches, run the test, then
   `python3 scripts/plugin_bisect.py bad` (still broken) or `python3 scripts/plugin_bisect.py good` (fixed).
   Exit code 1 means the search finished.
6. **Confirm** by deactivating only the culprit on a full plugin set. If nothing is found,
   suspect two plugins together, the theme, mu-plugins, cache or the server.
7. **Restore** with `python3 scripts/plugin_bisect.py restore` and delete the state file.
8. **Report**: culprit, versions, minimal reproduction, options (update, replace, setting
   change, wait for a fix) and a draft bug report for the plugin author.

## Output

```text
Round 2: 6 suspects, about 3 more round(s).
Suspects left active in this test (3): contact-forms-lite, gallery-grid, seo-tools
Run:
  wp plugin deactivate image-optimizer cache-booster cookie-notice-lite
Then test and answer: `plugin_bisect.py bad` (still broken) or `plugin_bisect.py good` (fixed).

Culprit: cache-booster
Confirm it: with only this plugin deactivated the problem should be gone.
  wp plugin deactivate cache-booster
```
