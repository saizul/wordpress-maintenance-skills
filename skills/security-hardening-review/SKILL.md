---
name: security-hardening-review
description: Review the security of a WordPress site and produce a prioritised hardening plan. A script checks wp-config.php without printing secrets (missing, placeholder, short or duplicate keys and salts, debug output shown to visitors, debug.log in a public path, file editor enabled, root database user, empty database password, disabled core auto-updates, world-readable wp-config.php), and a checklist covers administrators and 2FA, abandoned and nulled plugins, core checksums, PHP in uploads, exposed backups and .git, HTTPS and headers, monitoring and signs of compromise. Use when the user asks to secure or harden WordPress, run a security audit or review, check wp-config.php, or after a hack scare.
license: MIT
compatibility: Python 3.10+ standard library only. Reads a copy of wp-config.php; other checks use WP-CLI and curl run by or with the user. Read-only.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Security hardening review

Most WordPress compromises come from stolen or weak admin logins, outdated or pirated
plugins, and configuration mistakes. This review finds those first and orders fixes by
impact. It reads and reports; every change is the user's decision.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Secure my WordPress site", "security audit", "harden this install"
- "Is my wp-config.php OK?"
- A client is worried after a phishing email, a hack on another site, or a scanner warning

## When not to use

- The site is actively hacked (spam pages, redirects, unknown admins): treat it as an
  incident; preserve logs and backups before cleaning, and consider a professional cleanup
- Performance problems: `core-web-vitals-fixes`
- Server-wide hardening (SSH, firewall, OS updates): a server hardening guide fits better

## Workflow

1. **Check wp-config.php.** Never paste its contents into the chat; run the script on the server or on a copy:
   ```bash
   python3 scripts/wp_config_check.py /var/www/example.com/htdocs/wp-config.php
   ```
   It prints findings, never the database password, keys or salts. Exit code 1 means a high finding.
2. **Walk the checklist** in [references/hardening-checklist.md](references/hardening-checklist.md):
   accounts, software, server, monitoring. Run read-only commands with the user's permission.
3. **Look for signs of compromise** listed in the checklist. If any are found, stop the
   hardening plan and switch to incident handling.
4. **Prioritise**: high (exploitable now: weak admin access, known-vulnerable or nulled
   plugins, debug output, world-readable secrets), medium (missing defences), low (minor).
5. **Plan the fixes** with the exact setting or command and what to test after. Some fixes
   log everyone out (new salts) or can break features (XML-RPC, file permissions): say so.
6. **Do not change anything** without the user's approval for each item.

## Output

```text
tests/fixtures/wp-config-bad.php: 13 finding(s)
  [HIGH] salts-missing: keys/salts missing or placeholder: LOGGED_IN_SALT, NONCE_SALT, AUTH_KEY, SECURE_AUTH_KEY
      fix: Generate new ones with `wp config shuffle-salts` (logs everyone out)
  [HIGH] debug-display: WP_DEBUG is on and errors are displayed to visitors (paths and queries leak)
      fix: define('WP_DEBUG_DISPLAY', false); or turn WP_DEBUG off on production
  [HIGH] db-root: WordPress connects to MySQL as root
  ...
```

Then the prioritised plan: high items with fixes for today, medium items for this week,
monitoring to add.
