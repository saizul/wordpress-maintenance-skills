# wordpress-maintenance-skills

[![CI](https://github.com/saizul/wordpress-maintenance-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/wordpress-maintenance-skills/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/wordpress-maintenance-skills?sort=semver)](https://github.com/saizul/wordpress-maintenance-skills/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Agent Skills that turn Claude Code and Codex into a careful WordPress maintainer: updates in
safe batches, the broken plugin found in five rounds instead of thirty, backups that are
proven by a restore, calm outage handling, Core Web Vitals fixes and a security review.**

Whoever looks after WordPress sites (freelancers, agencies, in-house marketers, owners) does
the same jobs every month, usually under time pressure. These six skills give an AI agent a
repeatable, safe way to do them. The agent reads, measures and plans; changes to a live site
happen only when you approve them.

- **Deterministic helpers.** Five standard-library-only Python scripts plan updates from
  WP-CLI output, bisect plugins, check backup files, summarise PageSpeed Insights JSON and
  review `wp-config.php`, with text or JSON output and CI-friendly exit codes.
- **Safe by default.** Scripts are read-only and offline. Commands that change a site are
  printed for you to run, preferably on staging. Secrets are never printed.
- **Tested.** 60+ unit tests on Python 3.10-3.13 in CI, plus a validator for the skill format
  and the plugin manifests.

## Skills

| Skill | What it does | Try asking |
| --- | --- | --- |
| [update-safety-check](skills/update-safety-check/SKILL.md) | Classifies pending core, plugin and theme updates (patch/minor/major), raises risk for e-commerce, builders, forms, multilingual, cache and security plugins and the active theme, and orders them into batches with WP-CLI commands and a smoke-test checklist | "There are 23 updates on this client site. What is safe to run now?" |
| [plugin-conflict-isolation](skills/plugin-conflict-isolation/SKILL.md) | Binary search over active plugins with a state file and the minimal activate/deactivate commands per round | "Checkout broke after yesterday's updates. Which plugin is it?" |
| [backup-restore-drill](skills/backup-restore-drill/SKILL.md) | Checks the newest dump and files archive (age, size drop, cut-off dump, core tables, wp-config.php and uploads) and walks through a restore on staging | "Are this site's backups actually usable?" |
| [uptime-incident-runbook](skills/uptime-incident-runbook/SKILL.md) | Outside-in triage, symptom-to-layer table (5xx, 52x, 503, certificates), reversible mitigations, status updates in English and Bangla, post-incident review | "The site shows 502 for everyone, help" |
| [core-web-vitals-fixes](skills/core-web-vitals-fixes/SKILL.md) | Reads PageSpeed Insights JSON: field LCP/INP/CLS at p75, lab metrics, failing audits mapped to WordPress fixes in a safe order | "Why is the mobile score 41 and what do I fix first?" |
| [security-hardening-review](skills/security-hardening-review/SKILL.md) | Reviews wp-config.php without printing secrets and walks a hardening checklist: admins and 2FA, abandoned or nulled plugins, checksums, PHP in uploads, exposed files, monitoring | "Do a security review of this WordPress install" |

## Examples

All output below is real output from the fixtures in `tests/fixtures/` (invented sites and plugins).

**Update plan** from `wp plugin list --format=json`, `wp theme list --format=json` and `wp core check-update --format=json`:

```text
$ python3 skills/update-safety-check/scripts/update_plan.py --plugins plugins.json --themes themes.json --core core.json --core-version 6.8.3
| Batch | Type | Name | From | To | Change | Risk | Why |
|---:|---|---|---|---|---|---|---|
| 1 | plugin | classic-editor | 1.6.6 | 1.6.7 | patch | low | - |
| 1 | plugin | old-slider | 3.0.0 | 4.0.0 | major | low | inactive: update or delete it |
| 2 | plugin | gallery-grid | 2.1.0 | 2.2.0 | minor | medium | - |
| 2 | theme | studio | 2.4.1 | 2.4.2 | patch | medium | active theme (check custom templates and the child theme) |
| 3 | plugin | contact-forms-lite | 5.9.8 | 5.10.0 | minor | high | type: forms with stored entries |
| 4 | plugin | shop-checkout-pro | 8.9.3 | 9.0.0 | major | high | type: e-commerce or payments |
| 5 | core | wordpress | 6.8.3 | 6.9.1 | major | high | major WordPress release: test the editor, checkout and forms on staging first |

Commands, one batch at a time (check the site after each batch):
  # batch 1
  wp plugin update classic-editor
  wp plugin update old-slider
  # batch 2
  wp plugin update gallery-grid
  wp theme update studio
  # batch 3
  wp plugin update contact-forms-lite
  # batch 4
  wp plugin update shop-checkout-pro
  # batch 5
  wp core update && wp core update-db

High risk (3): contact-forms-lite, shop-checkout-pro, wordpress. Take a fresh backup and update these on staging first.
```

**Plugin bisect**: 12 active plugins, one kept on purpose, culprit found in 4 rounds:

```text
$ python3 skills/plugin-conflict-isolation/scripts/plugin_bisect.py start active.txt --keep shop-checkout-pro
Round 1: 11 suspects, about 4 more round(s).
Suspects left active in this test (6): contact-forms-lite, gallery-grid, seo-tools, image-optimizer, cache-booster, cookie-notice-lite
Run:
  wp plugin deactivate related-posts social-share backup-helper analytics-tag redirect-manager
Then test and answer: `plugin_bisect.py bad` (still broken) or `plugin_bisect.py good` (fixed).
$ python3 skills/plugin-conflict-isolation/scripts/plugin_bisect.py bad
Round 2: 6 suspects, about 3 more round(s).
Suspects left active in this test (3): contact-forms-lite, gallery-grid, seo-tools
Run:
  wp plugin deactivate image-optimizer cache-booster cookie-notice-lite
...
$ python3 skills/plugin-conflict-isolation/scripts/plugin_bisect.py good
Culprit: cache-booster
Confirm it: with only this plugin deactivated the problem should be gone.
  wp plugin deactivate cache-booster
Then restore the others with `plugin_bisect.py restore`.
```

**Backup check**: the newest dump is cut off and much smaller than usual:

```text
$ python3 skills/backup-restore-drill/scripts/backup_check.py example.com
Backups in example.com
  db    db/example-2026-12-10.sql.gz  2026-12-10 07:28  (5.0 h old, 18576 bytes, 7 generation(s))
  files files/example-2026-12-10.tar.gz  2026-12-10 07:38  (4.8 h old, 437 bytes, 1 generation(s))
Problems:
  - example-2026-12-10.sql.gz is 18576 bytes, under 50% of the typical 121831 bytes
  - example-2026-12-10.sql.gz: does not end with '-- Dump completed' (dump may be cut off)
Notes:
  - only one files backup: keep several generations (e.g. 7 daily, 4 weekly)
```

**Core Web Vitals** from a saved PageSpeed Insights API response:

```text
$ python3 skills/core-web-vitals-fixes/scripts/psi_report.py psi-mobile.json --top 4
https://example.com/ (mobile), Lighthouse performance 41
Field, this page (p75): LCP 4.6 s (poor), INP 310 ms (needs improvement), CLS 0.18 (needs improvement)
Field, whole origin (p75): LCP 3.9 s (needs improvement), INP 260 ms (needs improvement), CLS 0.09 (good)
Lab: LCP 6.1 s (poor), TBT 780 ms (poor), CLS 0.21 (needs improvement)
Core Web Vitals: FAIL (page field data)

Fix first:
1. [LCP] Reduce initial server response time, saves ~1.2 s
   WordPress fix: Slow server (TTFB): enable full-page caching, an object cache (Redis), and check slow plugins/queries; upgrade PHP
   - https://example.com/
2. [LCP] Eliminate render-blocking resources, saves ~0.9 s
   WordPress fix: Defer non-critical JS, inline critical CSS, load fonts with font-display: swap; a performance plugin can do this per page
   - https://example.com/wp-content/plugins/page-builder/css/frontend.min.css
   - https://example.com/wp-includes/js/jquery/jquery.min.js
3. [INP] Reduce the impact of third-party code, saves ~0.4 s
   WordPress fix: Delay or remove third-party scripts (chat widgets, pixels, embeds)
   - https://chat-widget.example.net/loader.js
4. [LCP] Reduce unused CSS, saves ~0.3 s
   WordPress fix: Remove unused CSS: disable page-builder widgets you do not use, load plugin CSS only where needed
   - https://example.com/wp-content/themes/studio/style.css
```

**wp-config.php review** (values are never printed):

```text
$ python3 skills/security-hardening-review/scripts/wp_config_check.py tests/fixtures/wp-config-bad.php
tests/fixtures/wp-config-bad.php: 13 finding(s)
  [HIGH] salts-missing: keys/salts missing or placeholder: LOGGED_IN_SALT, NONCE_SALT, AUTH_KEY, SECURE_AUTH_KEY
      fix: Generate new ones with `wp config shuffle-salts` (logs everyone out)
  [HIGH] debug-display: WP_DEBUG is on and errors are displayed to visitors (paths and queries leak)
      fix: define('WP_DEBUG_DISPLAY', false); or turn WP_DEBUG off on production
  [HIGH] db-root: WordPress connects to MySQL as root
      fix: Create a database user limited to this one database
  [HIGH] db-password-empty: DB_PASSWORD is empty
      fix: Set a strong password for the database user
  ...
  [MEDIUM] file-edit: the theme/plugin file editor in wp-admin is enabled (a stolen admin login becomes code execution)
      fix: define('DISALLOW_FILE_EDIT', true);
```

## Install

### Claude Code: plugin marketplace (recommended)

```text
/plugin marketplace add saizul/wordpress-maintenance-skills
/plugin install wordpress-maintenance-skills@wordpress-maintenance-skills
```

Plugin skills are namespaced, e.g. `/wordpress-maintenance-skills:update-safety-check`. Claude
also picks them up when your request matches a skill's description.

### Claude Code: copy the skills

```bash
git clone https://github.com/saizul/wordpress-maintenance-skills.git
mkdir -p ~/.claude/skills && cp -r wordpress-maintenance-skills/skills/* ~/.claude/skills/
```

Each release has one zip per skill and an all-skills zip under
[Releases](https://github.com/saizul/wordpress-maintenance-skills/releases).

### Codex CLI

```bash
git clone https://github.com/saizul/wordpress-maintenance-skills.git
mkdir -p ~/.agents/skills && cp -r wordpress-maintenance-skills/skills/* ~/.agents/skills/
```

[AGENTS.md](AGENTS.md) explains how Codex and other agents should use these skills.

### Any other agent

The skills follow the open [Agent Skills format](https://agentskills.io/specification): a
folder with `SKILL.md`, `scripts/` and `references/`. Every script also works on its own
with `--help`.

## Example prompts

- "Here is `wp plugin list --format=json` for a WooCommerce site. Make me an update plan."
- "The contact form stopped sending after updates. Find the plugin on staging."
- "Check the backups in /backups/example.com and tell me if I could restore today."
- "Our site shows Cloudflare error 522. Walk me through it."
- "Summarise these three PageSpeed JSON files and tell me the top three fixes."
- "Review this server's wp-config.php and give me a hardening plan."

## FAQ

**Will the agent change my live site?**
Not on its own. The scripts only read. The skills tell the agent to print commands and to run
them only after you approve each step, ideally on a staging copy.

**Do I need WP-CLI?**
It makes everything faster and exact. Without it, the skills fall back to information you copy
from wp-admin, and the commands become manual steps.

**Does it work with managed hosts and control panels?**
Yes. Most managed hosts and panels (CloudPanel, cPanel, Plesk, RunCloud) offer WP-CLI over SSH,
and their backups can be downloaded for `backup_check.py`.

**Are plugin names in the examples real?**
No. Fixtures use invented plugin names and example.com. Product names mentioned in the
references are trademarks of their owners; this project is independent.

## Roadmap

- `wordpress-cron-health`: stuck WP-Cron events and Action Scheduler queues
- `wordpress-migration`: host-to-host moves with search-replace and DNS cutover
- `woocommerce-health`: failed orders, payment gateway logs, stock sync
- Before/after comparison for PageSpeed results

## Contributing

New checks, fixtures and fixes are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md):

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python tools/validate_skills.py && ruff check . && ruff format --check . && pytest
```

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md) and report security issues privately
as described in [SECURITY.md](SECURITY.md).

## Author

Built by [Saizul Amin](https://saizul.com/).

## License

[MIT](LICENSE) (c) Saizul Amin
