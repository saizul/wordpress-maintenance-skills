---
name: core-web-vitals-fixes
description: Diagnose and fix Core Web Vitals (LCP, INP, CLS) on WordPress sites. A script reads a saved PageSpeed Insights API v5 JSON result and reports field data from real Chrome users (page and origin, 75th percentile, rated with Google's thresholds), Lighthouse lab metrics and the failing audits that matter most, each mapped to a concrete WordPress fix (page cache, hero image priority, lazy-load exclusions, deferring scripts, delaying third-party tags, image dimensions, font-display). Includes a safe order of changes. Use when the user mentions PageSpeed, Core Web Vitals, LCP, INP, CLS, a slow WordPress site, Search Console page experience warnings, or wants the site faster on mobile.
license: MIT
compatibility: Python 3.10+ standard library only. The PageSpeed Insights JSON is fetched by the user or with curl; the script itself is offline.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Core Web Vitals fixes for WordPress

Scores move when the right thing is fixed: usually the server response, the hero image and
too much JavaScript. This skill reads the measurement, names the biggest causes and maps
them to WordPress changes in a safe order.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Why is my PageSpeed score low?", "fix LCP/INP/CLS", "site is slow on mobile"
- Search Console reports poor or "needs improvement" URLs in Core Web Vitals
- Before and after a redesign or a new theme

## When not to use

- The site is down or returning errors: `uptime-incident-runbook`
- Slowness only in wp-admin: profile plugins and the database instead
- Hosting purchase decisions: give facts, the user decides

## Workflow

1. **Measure 3-5 key templates** (home, post, product, category, landing page), mobile first:
   ```bash
   curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=https://example.com/&strategy=mobile" > home-mobile.json
   ```
   Heavy use needs an API key (`&key=...`); the user keeps it out of the chat.
2. **Summarise each result.**
   ```bash
   python3 scripts/psi_report.py home-mobile.json
   python3 scripts/psi_report.py home-mobile.json --json --top 10
   ```
   Exit code 1 means Core Web Vitals fail. Field data decides pass/fail; lab data shows causes.
3. **Find the theme, plugin or server behind each top item**: open the URLs in the examples,
   check which plugin loads which script, check TTFB with and without cache.
4. **Propose changes in the safe order** from
   [references/wordpress-cwv-playbook.md](references/wordpress-cwv-playbook.md): caching and
   images first, then deferring scripts, then removing heavy plugins. Each change with the
   expected metric and the risk (what to test after).
5. **Apply only with the user's approval**, on staging when possible, one group at a time.
6. **Re-measure** the same URLs and strategy. Remind the user that field data updates over
   28 days.

## Output

```text
https://example.com/ (mobile), Lighthouse performance 41
Field, this page (p75): LCP 4.6 s (poor), INP 310 ms (needs improvement), CLS 0.18 (needs improvement)
Field, whole origin (p75): LCP 3.9 s (needs improvement), INP 260 ms (needs improvement), CLS 0.09 (good)
Lab: LCP 6.1 s (poor), TBT 780 ms (poor), CLS 0.21 (needs improvement)
Core Web Vitals: FAIL (page field data)

Fix first:
1. [LCP] Reduce initial server response time, saves ~1.2 s
   WordPress fix: Slow server (TTFB): enable full-page caching, an object cache (Redis), and check slow plugins/queries; upgrade PHP
```

Then a short plan: three changes, expected effect, what to test.
