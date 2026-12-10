#!/usr/bin/env python3
"""Review a wp-config.php for common security settings without printing any secret.

Checks:
- authentication keys and salts are set, unique and not the sample placeholder
- WP_DEBUG / WP_DEBUG_DISPLAY / WP_DEBUG_LOG (errors shown to visitors, log in a public path)
- DISALLOW_FILE_EDIT (theme and plugin editor in wp-admin)
- FORCE_SSL_ADMIN, table prefix "wp_", DB_USER "root", empty DB_PASSWORD
- automatic core updates disabled, WP_ENVIRONMENT_TYPE
- file permissions of wp-config.php itself (world-readable)

Values of DB_PASSWORD, keys and salts are never printed; only their presence and quality.
Read-only.

    python3 wp_config_check.py /var/www/example.com/htdocs/wp-config.php

Exit codes: 0 = no high findings, 1 = at least one high finding, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
from pathlib import Path

SALT_KEYS = (
    "AUTH_KEY",
    "SECURE_AUTH_KEY",
    "LOGGED_IN_KEY",
    "NONCE_KEY",
    "AUTH_SALT",
    "SECURE_AUTH_SALT",
    "LOGGED_IN_SALT",
    "NONCE_SALT",
)
PLACEHOLDER = "put your unique phrase here"
DEFINE_RE = re.compile(
    r"""define\s*\(\s*['"](?P<name>\w+)['"]\s*,\s*(?P<value>'(?:\\.|[^'])*'|"(?:\\.|[^"])*"|[^)]+?)\s*\)\s*;"""
)
PREFIX_RE = re.compile(r"""\$table_prefix\s*=\s*['"](?P<prefix>[^'"]*)['"]""")


def strip_comments(php: str) -> str:
    php = re.sub(r"/\*.*?\*/", "", php, flags=re.S)
    return "\n".join(re.sub(r"(^|\s)(//|#).*$", "", line) for line in php.splitlines())


def parse(php: str) -> tuple[dict[str, str], str | None]:
    code = strip_comments(php)
    defines: dict[str, str] = {}
    for m in DEFINE_RE.finditer(code):
        v = m.group("value").strip()
        if v[:1] in "'\"" and v[-1:] == v[:1]:
            v = v[1:-1]
        defines[m.group("name")] = v
    pm = PREFIX_RE.search(code)
    return defines, pm.group("prefix") if pm else None


def truthy(v: str | None) -> bool | None:
    if v is None:
        return None
    return v.strip().lower() in ("true", "1", "'1'", "on")


def check(php: str, mode: int | None = None) -> list[dict]:
    d, prefix = parse(php)
    f: list[dict] = []

    def add(level: str, code: str, msg: str, fix: str = "") -> None:
        f.append({"level": level, "code": code, "message": msg, "fix": fix})

    missing = [k for k in SALT_KEYS if k not in d]
    placeholder = [k for k in SALT_KEYS if k in d and PLACEHOLDER in d[k]]
    short = [k for k in SALT_KEYS if k in d and PLACEHOLDER not in d[k] and len(d[k]) < 32]
    values = [d[k] for k in SALT_KEYS if k in d and PLACEHOLDER not in d[k]]
    if missing or placeholder:
        add(
            "high",
            "salts-missing",
            f"keys/salts missing or placeholder: {', '.join(missing + placeholder)}",
            "Generate new ones with `wp config shuffle-salts` (logs everyone out)",
        )
    if short:
        add(
            "medium",
            "salts-short",
            f"keys/salts shorter than 32 characters: {', '.join(short)}",
            "wp config shuffle-salts",
        )
    if len(values) != len(set(values)):
        add("medium", "salts-duplicate", "some keys/salts have the same value", "wp config shuffle-salts")

    debug = truthy(d.get("WP_DEBUG"))
    display = d.get("WP_DEBUG_DISPLAY")
    if debug and (display is None or truthy(display)):
        add(
            "high",
            "debug-display",
            "WP_DEBUG is on and errors are displayed to visitors (paths and queries leak)",
            "define('WP_DEBUG_DISPLAY', false); or turn WP_DEBUG off on production",
        )
    log = d.get("WP_DEBUG_LOG")
    if debug and log is not None and truthy(log):
        add(
            "medium",
            "debug-log-public",
            "WP_DEBUG_LOG writes to wp-content/debug.log, which is web-accessible on many servers",
            "Log to a path outside the web root: define('WP_DEBUG_LOG', '/var/log/wp/example-debug.log');",
        )
    if truthy(d.get("DISALLOW_FILE_EDIT")) is not True and truthy(d.get("DISALLOW_FILE_MODS")) is not True:
        add(
            "medium",
            "file-edit",
            "the theme/plugin file editor in wp-admin is enabled (a stolen admin login becomes code execution)",
            "define('DISALLOW_FILE_EDIT', true);",
        )
    if truthy(d.get("FORCE_SSL_ADMIN")) is False:
        add(
            "medium",
            "ssl-admin",
            "FORCE_SSL_ADMIN is set to false",
            "define('FORCE_SSL_ADMIN', true); once HTTPS works",
        )
    if prefix == "wp_":
        add(
            "low",
            "table-prefix",
            "table prefix is the default 'wp_' (minor: only slows down automated SQL injection payloads)",
            "Not worth changing on a live site; use a random prefix on new installs",
        )
    if d.get("DB_USER", "").lower() == "root":
        add(
            "high",
            "db-root",
            "WordPress connects to MySQL as root",
            "Create a database user limited to this one database",
        )
    if "DB_PASSWORD" in d and d["DB_PASSWORD"] == "":
        add("high", "db-password-empty", "DB_PASSWORD is empty", "Set a strong password for the database user")
    if truthy(d.get("AUTOMATIC_UPDATER_DISABLED")) or d.get("WP_AUTO_UPDATE_CORE", "").lower() == "false":
        add(
            "medium",
            "auto-updates-off",
            "automatic core updates are disabled (security releases will wait for someone to click)",
            "Allow at least minor updates: define('WP_AUTO_UPDATE_CORE', 'minor');",
        )
    if "WP_ENVIRONMENT_TYPE" not in d:
        add("info", "environment", "WP_ENVIRONMENT_TYPE is not set", "define('WP_ENVIRONMENT_TYPE', 'production');")
    if mode is not None and mode & stat.S_IROTH:
        add(
            "high",
            "config-world-readable",
            f"wp-config.php is world-readable (mode {stat.S_IMODE(mode):o}); "
            "other users on the server can read the DB password",
            "chmod 640 wp-config.php (owner = site user, group = web server group)",
        )
    order = {"high": 0, "medium": 1, "low": 2, "info": 3}
    return sorted(f, key=lambda x: order[x["level"]])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("wp_config", help="path to wp-config.php")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    path = Path(args.wp_config)
    try:
        php = path.read_text(encoding="utf-8", errors="replace")
        mode = os.stat(path).st_mode if os.name == "posix" else None
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings = check(php, mode)
    if args.json:
        print(json.dumps({"file": str(path), "findings": findings}, indent=2))
    else:
        print(f"{path}: {len(findings)} finding(s)")
        for x in findings:
            print(f"  [{x['level'].upper()}] {x['code']}: {x['message']}")
            if x["fix"]:
                print(f"      fix: {x['fix']}")
    return 1 if any(x["level"] == "high" for x in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
