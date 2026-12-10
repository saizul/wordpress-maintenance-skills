#!/usr/bin/env python3
"""Turn `wp plugin list` / `wp theme list` / `wp core check-update` JSON into a safe update plan.

Each pending update is classified as patch, minor or major from the version numbers, given a
risk level (major versions, page builders, e-commerce, membership, multilingual, caching and
security plugins are riskier) and put in an order: low-risk first, one high-risk update at a
time, core last unless it is a security release. Read-only: it never runs an update.

    wp plugin list --format=json > plugins.json
    wp theme list --format=json > themes.json
    wp core check-update --format=json > core.json
    python3 update_plan.py --plugins plugins.json --themes themes.json --core core.json --core-version 6.8.3

Exit codes: 0 = plan printed (or nothing to update), 1 = at least one high-risk update, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

#: Slug fragments of plugin types that change data, checkout or front-end output.
RISKY_KEYWORDS = {
    "e-commerce or payments": ("woocommerce", "commerce", "checkout", "payment", "gateway", "edd", "shop", "cart"),
    "page builder": ("elementor", "builder", "divi", "beaver", "bricks", "oxygen", "visual-composer", "wpbakery"),
    "membership or LMS": ("member", "subscription", "learndash", "lms", "course", "restrict"),
    "multilingual": ("wpml", "polylang", "translatepress", "multilingual", "weglot"),
    "cache or performance": ("cache", "rocket", "optimize", "minify", "litespeed", "autoptimize", "perfmatters"),
    "security or firewall": ("security", "firewall", "wordfence", "sucuri", "ithemes", "solid-security", "limit-login"),
    "forms with stored entries": ("forms", "form-", "gravity", "ninja", "fluent", "wpforms"),
    "SEO (redirects and sitemaps)": ("seo", "redirect", "sitemap", "rank-math", "yoast"),
    "backup or migration": ("backup", "migrat", "duplicator", "updraft"),
}
LEVEL_RISK = {"major": 3, "minor": 2, "patch": 1, "unknown": 2}
RISK_NAMES = {1: "low", 2: "medium", 3: "high"}


def parse_version(v: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:3]) if nums else ()


def change_level(current: str, new: str) -> str:
    """'major', 'minor', 'patch' or 'unknown'. WordPress core: x.y is the major version."""
    a, b = parse_version(current), parse_version(new)
    if not a or not b:
        return "unknown"
    a = a + (0,) * (3 - len(a))
    b = b + (0,) * (3 - len(b))
    if b[0] != a[0]:
        return "major"
    if b[1] != a[1]:
        return "minor"
    return "patch"


def plugin_category(slug: str) -> str:
    s = slug.lower()
    for name, words in RISKY_KEYWORDS.items():
        if any(w in s for w in words):
            return name
    return ""


def items_from(path: str | None, kind: str) -> list[dict]:
    if not path:
        return []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for row in data:
        if row.get("update") not in ("available", True, "yes"):
            continue
        if not row.get("update_version"):
            continue
        out.append(
            {
                "kind": kind,
                "name": row.get("name", "?"),
                "status": row.get("status", ""),
                "current": str(row.get("version", "")),
                "new": str(row["update_version"]),
            }
        )
    return out


def core_items(path: str | None, current: str | None) -> list[dict]:
    if not path:
        return []
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not data:
        return []
    newest = max(data, key=lambda r: parse_version(str(r.get("version", ""))))
    return [
        {
            "kind": "core",
            "name": "wordpress",
            "status": "core",
            "current": current or "?",
            "new": str(newest.get("version")),
            "update_type": newest.get("update_type", ""),
        }
    ]


def assess(item: dict) -> dict:
    level = change_level(item["current"], item["new"])
    if item["kind"] == "core":
        # WordPress: 6.8 -> 6.9 is a major release; 6.8.2 -> 6.8.3 is a minor/security release
        a, b = parse_version(item["current"]), parse_version(item["new"])
        level = "major" if a[:2] != b[:2] else "patch"
    risk = LEVEL_RISK[level]
    reasons = [f"{level} version change {item['current']} -> {item['new']}"]
    category = plugin_category(item["name"]) if item["kind"] == "plugin" else ""
    if category:
        risk = min(3, risk + 1)
        reasons.append(f"type: {category}")
    if item["kind"] == "theme" and item["status"] in ("active", "parent"):
        risk = min(3, risk + 1)
        reasons.append("active theme (check custom templates and the child theme)")
    if item["kind"] == "core" and level == "major":
        risk = 3
        reasons.append("major WordPress release: test the editor, checkout and forms on staging first")
    if item["status"] == "inactive":
        risk = 1
        reasons.append("inactive: update or delete it")
    return {**item, "level": level, "risk": RISK_NAMES[risk], "risk_score": risk, "reasons": reasons}


def plan(items: list[dict]) -> list[dict]:
    assessed = [assess(i) for i in items]
    core = [i for i in assessed if i["kind"] == "core"]
    rest = sorted(
        (i for i in assessed if i["kind"] != "core"),
        key=lambda i: (i["risk_score"], i["kind"] != "plugin", i["name"]),
    )
    # Core security/patch releases go first; major core releases go last.
    first = [c for c in core if c["level"] == "patch"]
    last = [c for c in core if c["level"] != "patch"]
    ordered = first + rest + last
    batch = 0
    for i, item in enumerate(ordered):
        prev = ordered[i - 1] if i else None
        if item["risk"] == "high" or prev is None or prev["risk"] == "high" or prev["risk"] != item["risk"]:
            batch += 1
        item["batch"] = batch
        item["command"] = (
            "wp core update && wp core update-db"
            if item["kind"] == "core"
            else f"wp {item['kind']} update {item['name']}"
        )
    return ordered


def render(ordered: list[dict]) -> str:
    if not ordered:
        return "Nothing to update."
    lines = ["| Batch | Type | Name | From | To | Change | Risk | Why |", "|---:|---|---|---|---|---|---|---|"]
    for i in ordered:
        why = "; ".join(i["reasons"][1:]) or "-"
        lines.append(
            f"| {i['batch']} | {i['kind']} | {i['name']} | {i['current']} | {i['new']} | "
            f"{i['level']} | {i['risk']} | {why} |"
        )
    lines.append("")
    lines.append("Commands, one batch at a time (check the site after each batch):")
    batch = None
    for i in ordered:
        if i["batch"] != batch:
            batch = i["batch"]
            lines.append(f"  # batch {batch}")
        lines.append(f"  {i['command']}")
    high = [i["name"] for i in ordered if i["risk"] == "high"]
    if high:
        lines.append("")
        lines.append(
            f"High risk ({len(high)}): {', '.join(high)}. Take a fresh backup and update these on staging first."
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--plugins", help="JSON from `wp plugin list --format=json`")
    p.add_argument("--themes", help="JSON from `wp theme list --format=json`")
    p.add_argument("--core", help="JSON from `wp core check-update --format=json`")
    p.add_argument("--core-version", help="current WordPress version (`wp core version`)")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    if not (args.plugins or args.themes or args.core):
        p.error("give at least one of --plugins, --themes, --core")
    try:
        items = (
            items_from(args.plugins, "plugin")
            + items_from(args.themes, "theme")
            + core_items(args.core, args.core_version)
        )
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    ordered = plan(items)
    print(json.dumps(ordered, indent=2) if args.json else render(ordered))
    return 1 if any(i["risk"] == "high" for i in ordered) else 0


if __name__ == "__main__":
    sys.exit(main())
