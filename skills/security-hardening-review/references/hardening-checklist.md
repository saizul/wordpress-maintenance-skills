# WordPress hardening checklist

Ordered by impact for a typical small business site. Each item says how to check it.

## Accounts and logins

| Item | Check |
|---|---|
| Every administrator is a real, current person | `wp user list --role=administrator --fields=ID,user_login,user_email,user_registered` |
| No shared admin logins; staff get Editor/Shop manager roles | same list, ask the owner |
| Two-factor authentication for administrators | a 2FA plugin or the host's SSO |
| Login rate limiting / brute-force protection | WAF, fail2ban or a limit-login plugin |
| Application passwords only where needed | `wp user application-password list <user>` |
| XML-RPC disabled if nothing uses it (Jetpack and some apps do) | `curl -s -o /dev/null -w '%{http_code}' -X POST https://example.com/xmlrpc.php` |

## Software

| Item | Check |
|---|---|
| Core, plugins, themes up to date | `wp core check-update`, `wp plugin list --update=available` |
| No abandoned plugins (no update for 2+ years) or nulled/pirated premium plugins | plugin pages; remove pirated copies, they often contain backdoors |
| Inactive plugins and themes removed | `wp plugin list --status=inactive`, `wp theme list --status=inactive` (keep one default theme) |
| Supported PHP version | `php -v`, the host panel |
| Core files unchanged | `wp core verify-checksums`, `wp plugin verify-checksums --all` |

## Configuration (wp_config_check.py covers most of these)

- Unique keys and salts; `DISALLOW_FILE_EDIT`; debug display off; DB user is not root
- `wp-config.php` mode 640 or 600; uploads folder not executable

## Server

| Item | Check |
|---|---|
| PHP execution blocked in `wp-content/uploads` | `curl -I https://example.com/wp-content/uploads/test.php` should be 403/404 after placing a harmless test file |
| Directory listing off | open `/wp-content/uploads/` in a browser |
| `debug.log`, `.git`, backups and `.sql` files not downloadable | request them; expect 403/404 |
| HTTPS everywhere with HSTS | `curl -I https://example.com/` |
| Security headers (`X-Content-Type-Options`, `Referrer-Policy`, a CSP if feasible) | response headers |
| SFTP/SSH with keys, no FTP | host panel |

## Monitoring and recovery

- Off-site backups with a tested restore (see `backup-restore-drill`)
- Uptime monitoring and alerts to a real person (see `uptime-incident-runbook`)
- File change monitoring or a malware scanner
- An admin email address that someone reads

## Signs of compromise (escalate, do not just "clean up")

Unknown admin users, PHP files in uploads, spam pages in Google results (`site:example.com`
with pharma or casino words), redirects only on mobile or only from Google, outgoing spam
mail, new cron events you did not add (`wp cron event list`).
