# Update checklist

## Before

- [ ] Fresh backup of files **and** database, stored off the server, with a tested restore
      (see the `backup-restore-drill` skill)
- [ ] Note the current versions: `wp core version`, `wp plugin list`, `wp theme list`
- [ ] Read the changelog of every major update and every high-risk plugin
- [ ] Check the plugin's "Tested up to" WordPress version and the "Requires PHP" value
- [ ] Pick a quiet hour (look at analytics for the lowest-traffic time)
- [ ] For shops: pause marketing sends; know how to put the site in maintenance mode
- [ ] Staging site available for high-risk updates (`wp db export`, copy files, search-replace the URL)

## During

- One batch at a time, in the order of the plan
- After each batch: load the home page, a post, a product, the cart and checkout, a form,
  and wp-admin; check `wp-content/debug.log` or the PHP error log
- Database updates: some plugins (e-commerce, forms, SEO) ask to "update the database" after
  the code update. Run it only after the backup, and only once.

## Smoke test list (adapt per site)

| Page | Check |
|---|---|
| Home | loads, no layout shift, menus work |
| Single post / product | images, prices, add to cart |
| Cart and checkout | totals, shipping, payment method shows, test order in sandbox |
| Contact / order forms | submit a test entry, email arrives |
| Login / my account | log in and out |
| wp-admin | dashboard, editor opens, media upload |

## Rolling back one plugin

```bash
wp plugin install <slug> --version=<old-version> --force
# or deactivate it until a fix is released
wp plugin deactivate <slug>
```

Premium plugins without a public version history: keep the previous zip before updating.

## Never

- Update everything at once on a live shop without a backup
- Enable auto-updates for page builders or e-commerce plugins on a site you cannot watch
- Ignore a pending database update notice for days
