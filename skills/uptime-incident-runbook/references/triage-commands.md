# Triage commands

Run from your own computer first (outside view), then on the server. Replace example.com.

## Outside view (2 minutes)

```bash
curl -sS -o /dev/null -w 'status=%{http_code} ttfb=%{time_starttransfer}s total=%{time_total}s ip=%{remote_ip}\n' https://example.com/
curl -sSI https://example.com/ | head -20          # status, server, cf-ray, cache headers
dig +short example.com A; dig +short example.com AAAA
dig +short NS example.com
echo | openssl s_client -connect example.com:443 -servername example.com 2>/dev/null | openssl x509 -noout -dates
```

| Symptom | Likely layer |
|---|---|
| DNS returns nothing or the wrong IP | DNS (expired domain, changed nameservers, deleted record) |
| Cloudflare 52x page (520-526) | origin server or SSL between CDN and origin |
| 502 / 504 from nginx | PHP-FPM down, overloaded or timing out |
| 500 / "critical error" page | PHP fatal error (plugin, theme, PHP version) |
| 503 | maintenance mode (`.maintenance` file), or rate limiting |
| Certificate expired | renewal failed (certbot timer, DNS validation) |
| 200 but blank or wrong content | cache serving an error page, hacked site, wrong deploy |

## Server view

```bash
uptime; free -m; df -h /; df -i /
systemctl status nginx php8.3-fpm mariadb --no-pager | grep -E 'Active|Main PID'
journalctl -u php8.3-fpm --since '30 min ago' --no-pager | tail -50
tail -n 100 /var/log/nginx/error.log
tail -n 100 /var/www/example.com/htdocs/wp-content/debug.log
ls -la /var/www/example.com/htdocs/.maintenance 2>/dev/null
mysqladmin status
```

## Quick, reversible mitigations

| Problem | Mitigation | Undo |
|---|---|---|
| Disk full | delete old logs/backups you have copies of; `journalctl --vacuum-size=200M` | n/a |
| PHP-FPM workers exhausted | `systemctl restart php8.3-fpm`; then find the slow requests | n/a |
| Plugin fatal | `wp plugin deactivate <slug> --skip-plugins --skip-themes` | `wp plugin activate <slug>` |
| Stuck maintenance mode | `rm .maintenance` after checking no update is running | n/a |
| Bad bot traffic | block the IP range or user agent at the CDN/WAF | remove the rule |
| Database crashed tables | `mysqlcheck --auto-repair <db>` after a backup | n/a |

Write down every command you ran and when: it becomes the incident timeline.
