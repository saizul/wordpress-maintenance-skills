# Isolation methods

Pick the least disruptive method that can reproduce the problem.

| Method | Visitors affected | Good for |
|---|---|---|
| Staging copy + `plugin_bisect.py` | none | anything, the default |
| Health Check & Troubleshooting plugin (troubleshooting mode) | none, only your session | front-end and admin issues you can see while logged in |
| `wp --skip-plugins=<a,b> <command>` | none | errors in WP-CLI, cron or REST calls you can trigger from the shell |
| Deactivating on live | everyone | only during a maintenance window, never on a busy shop |

## Reproduce first

Write the test down before the first round, so every round is judged the same way:

- the exact URL, user role and steps
- what "broken" looks like (error text, console error, wrong price, layout)
- browser cache and page cache cleared between rounds (`wp cache flush`, purge the CDN)

## Things that look like plugin conflicts but are not

- The theme: switch to a default theme first (`wp theme activate twentytwentyfive`)
- mu-plugins in `wp-content/mu-plugins/` (cannot be deactivated, only moved)
- Object cache or page cache serving old output
- Server: PHP version, `memory_limit`, ModSecurity / WAF rules, CDN minification
- Two plugins together (A + B): bisect finds one of them; confirm by deactivating only that
  one, then test it with the other's settings changed

## Reporting to the plugin author

Include: WordPress, PHP and plugin versions, the minimal plugin set that reproduces it, the
steps, and the error from `debug.log`. Remove keys, emails and customer data.
