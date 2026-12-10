# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-10

### Added

- `update-safety-check`: `update_plan.py` turns WP-CLI plugin, theme and core update JSON into risk-ordered batches with commands; update checklist and smoke tests
- `plugin-conflict-isolation`: `plugin_bisect.py` binary search over active plugins with a state file and minimal activate/deactivate commands per round; isolation methods reference
- `backup-restore-drill`: `backup_check.py` checks age, size drops, dump completeness, core tables and archive contents; staging restore drill
- `uptime-incident-runbook`: triage commands, symptom-to-layer table, reversible mitigations, status updates in English and Bangla, post-incident review
- `core-web-vitals-fixes`: `psi_report.py` summarises PageSpeed Insights JSON (field and lab) and maps failing audits to WordPress fixes; playbook with thresholds and safe order
- `security-hardening-review`: `wp_config_check.py` reviews wp-config.php without printing secrets; hardening checklist and signs of compromise
- Skill validator, plugin manifests, CI and release workflow.

[Unreleased]: https://github.com/saizul/wordpress-maintenance-skills/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/saizul/wordpress-maintenance-skills/releases/tag/v0.1.0
