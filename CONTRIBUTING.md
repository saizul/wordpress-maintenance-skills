# Contributing to wordpress-maintenance-skills

Thank you for helping! New checks, new skills, fixes and clearer docs are all welcome.
Comment on an issue before you start so nobody else picks the same one.

## Good first issues

1. update_plan.py: read `wp plugin list --update=available` CSV as well as JSON
2. update_plan.py: flag plugins whose "Requires PHP" is above the server's PHP version
3. plugin_bisect.py: `--themes` mode to include the theme as a suspect
4. backup_check.py: read restic or borg snapshot listings
5. psi_report.py: compare two PageSpeed results (before/after) and print the deltas
6. wp_config_check.py: check `wp-content/uploads/.htaccess` or nginx rules that block PHP in uploads
7. New skill: wordpress-cron-health (stuck or missed WP-Cron events, Action Scheduler queues)
8. New skill: wordpress-migration (host to host with search-replace and DNS cutover)

## Development setup

```bash
git clone https://github.com/saizul/wordpress-maintenance-skills.git
cd wordpress-maintenance-skills
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python tools/validate_skills.py
ruff check . && ruff format --check .
pytest
```

## Write a new skill

1. Copy `templates/skill/` to `skills/<your-skill>/` and rename it in the frontmatter.
2. Write the description with a clear "Use when ..." sentence.
3. Keep `SKILL.md` under 400 lines; move detail to `references/`.
4. Add the skill to `.claude-plugin/marketplace.json` and add tests for its script.

## Quality bar

- Scripts are read-only, offline and standard-library only; they never print secrets.
- Findings say what is wrong, where, and how to fix it.
- Fixtures use example.com and invented values; never real configs, logs or keys.

## Pull request process

Run the validator, ruff and pytest locally, update `CHANGELOG.md` under *Unreleased*, and
describe what you tested in the PR.
