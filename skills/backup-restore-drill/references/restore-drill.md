# Restore drill (staging)

Do this once a month and after every change to the backup setup. Time it: the result is
your real recovery time.

## 1. Prepare a staging target

- A separate server, container or subdomain with its own database. Never restore over production.
- Block indexing and outgoing mail on staging (`wp option update blog_public 0`; a mail-catching plugin or SMTP sink).

## 2. Restore files

```bash
mkdir -p /var/www/staging && tar -xzf files-2026-12-10.tar.gz -C /var/www/staging
```

## 3. Restore the database

```bash
mysql -e "CREATE DATABASE staging_wp"
gunzip -c db-2026-12-10.sql.gz | mysql staging_wp
```

Edit `wp-config.php` on staging: database name, user, password; set `WP_ENVIRONMENT_TYPE` to `staging`.

## 4. Change the URL

```bash
wp search-replace 'https://example.com' 'https://staging.example.com' --all-tables --precise --dry-run
wp search-replace 'https://example.com' 'https://staging.example.com' --all-tables --precise
wp cache flush
```

## 5. Verify

| Check | How |
|---|---|
| Site loads | home, a post, a product page |
| Newest content is there | the latest post/order date matches the backup time |
| Media | open three recent images in the media library |
| Logins work | log in as an admin user |
| Orders / form entries | the latest ones exist (count with WP-CLI or the plugin screen) |
| No fatal errors | `wp-content/debug.log` |

## 6. Record

Date, backup file names, time taken per step, problems found and fixed. Keep it with the
backup notes so the next restore (the real one) follows a tested path.

## Rules of thumb

- 3-2-1: three copies, two kinds of storage, one off-site (and not reachable with the web
  server's credentials, so ransomware or a hacked site cannot delete it)
- Keep generations: for example 7 daily, 4 weekly, 3 monthly
- Encrypt off-site backups; they contain password hashes and customer data
- The database is the part that changes every minute on a shop; back it up more often than files
