---
name: uptime-incident-runbook
description: Guide a calm, step-by-step response when a WordPress or web site is down, slow or throwing errors. Covers the first two minutes from outside (HTTP status, DNS, TLS certificate dates, CDN headers), a symptom-to-layer table for 5xx, Cloudflare 52x, 503 maintenance mode and expired certificates, server checks for disk, memory, PHP-FPM, nginx and database, quick reversible mitigations, status update templates in English and Bangla, and a blameless post-incident review. Use when the user says the site is down, not loading, very slow, shows 502, 503, 504 or 52x errors, a monitor alert fired, or wants an incident runbook or post-mortem.
license: MIT
compatibility: Reference-only skill. Commands assume Linux with nginx, PHP-FPM and MySQL/MariaDB; adapt for other stacks.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Uptime incident runbook

During an outage the goal is to restore service first and understand it later, while
keeping visitors and the owner informed. Every change must be reversible and written down.

## When to use

- "The site is down", "website not loading", "502/503/504", "error 521/522/525"
- An uptime monitor or customer reported an outage
- The user wants a runbook or a post-incident review for a past outage

## When not to use

- A single PHP error with the site otherwise up: read the log (see `plugin-conflict-isolation`)
- Slow pages but no outage: `core-web-vitals-fixes`
- Signs of a hack (spam pages, unknown admins): treat as a security incident, see `security-hardening-review`

## Workflow

1. **Confirm and scope** from outside with the commands in
   [references/triage-commands.md](references/triage-commands.md): which URLs, all visitors
   or some, since when. Check DNS, TLS dates and the CDN in front.
2. **Post a first status update** if customers are affected, using
   [references/status-updates.md](references/status-updates.md). Facts only, next update time.
3. **Find the layer** with the symptom table: DNS, CDN, web server, PHP, database, application.
4. **Check the server** (with the user's permission for SSH): disk and inodes, memory, service
   status, recent errors. Note every command and its time.
5. **Mitigate** with the smallest reversible step (restart a service, deactivate one plugin,
   remove a stuck `.maintenance` file, free disk space). Ask before anything destructive:
   deleting files, restoring backups, changing DNS.
6. **Verify** from outside again, then post the resolved update.
7. **Review** within a few days: timeline, impact, root cause, contributing factors, actions
   with owners. Blameless: systems and processes, not people.

## Output

During the incident: a running log.

```text
14:02 site returns 502 from nginx (all URLs); DNS and TLS fine
14:05 php8.3-fpm active, 0 idle workers, max_children reached in log
14:07 restarted php8.3-fpm (user approved); site 200 again
14:10 slow requests from /wp-json/... by one plugin's sync job; disabled the job, monitoring
```

After: the post-incident review with action items.
