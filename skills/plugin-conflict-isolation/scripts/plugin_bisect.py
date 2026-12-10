#!/usr/bin/env python3
"""Find the plugin that causes a problem by halving the active plugin list (binary search).

With 30 active plugins, deactivating one at a time can take 30 rounds; halving takes about 5.
The script keeps its state in a small JSON file and prints the exact WP-CLI commands for each
round. It never runs them: you (or the agent, with your permission) run them on a staging
copy, test, and report "good" (problem gone) or "bad" (problem still there).

    wp plugin list --status=active --field=name > active.txt
    python3 plugin_bisect.py start active.txt --keep woocommerce   # plugins the test needs
    python3 plugin_bisect.py bad      # problem still happens with the current set
    python3 plugin_bisect.py good     # problem gone with the current set
    python3 plugin_bisect.py status
    python3 plugin_bisect.py restore  # commands to reactivate everything

Exit codes: 0 = ok, 1 = culprit found (or no plugin causes it), 2 = error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_STATE = ".plugin-bisect.json"


def load(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"error: no bisect in progress ({path} not found); run `start` first")
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, state: dict) -> None:
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def read_plugins(path: str) -> list[str]:
    text = Path(path).read_text(encoding="utf-8")
    if text.lstrip().startswith("["):
        data = json.loads(text)
        names = [row["name"] if isinstance(row, dict) else str(row) for row in data]
        if data and isinstance(data[0], dict):
            names = [r["name"] for r in data if r.get("status", "active") in ("active", "active-network")]
    else:
        names = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]
    return list(dict.fromkeys(names))


def round_commands(state: dict) -> list[str]:
    """Commands for the current round: only the first half of the suspects (plus --keep) stays active."""
    suspects = state["suspects"]
    half = suspects[: (len(suspects) + 1) // 2]
    state["testing"] = half
    to_off = {p for p in state["all"] if p not in half and p not in state["keep"]}
    was_off = set(state.get("previous_off", []))
    activate = [p for p in state["all"] if p in was_off and p not in to_off]
    deactivate = [p for p in state["all"] if p in to_off and p not in was_off]
    state["previous_off"] = [p for p in state["all"] if p in to_off]
    cmds = []
    if activate:
        cmds.append("wp plugin activate " + " ".join(activate))
    if deactivate:
        cmds.append("wp plugin deactivate " + " ".join(deactivate))
    return cmds


def describe(state: dict) -> str:
    s = state["suspects"]
    if len(s) == 1:
        return (
            f"Culprit: {s[0]}\n"
            "Confirm it: with only this plugin deactivated the problem should be gone.\n"
            f"  wp plugin deactivate {s[0]}\n"
            "Then restore the others with `plugin_bisect.py restore`."
        )
    if not s:
        return (
            "No single plugin explains it: the problem also happens with all suspects off.\n"
            "Check the theme (switch to a default theme), mu-plugins, server config and the plugins in --keep."
        )
    lines = [
        f"Round {state['round']}: {len(s)} suspects, about {max(1, (len(s) - 1).bit_length())} more round(s).",
        f"Suspects left active in this test ({len(state['testing'])}): {', '.join(state['testing'])}",
        "Run:",
    ]
    lines += [f"  {c}" for c in state["commands"]]
    lines.append("Then test and answer: `plugin_bisect.py bad` (still broken) or `plugin_bisect.py good` (fixed).")
    return "\n".join(lines)


def cmd_start(args: argparse.Namespace, path: Path) -> int:
    plugins = read_plugins(args.plugins)
    keep = [k for k in (args.keep or []) if k]
    suspects = [p for p in plugins if p not in keep]
    if not suspects:
        print("error: no suspects left after --keep", file=sys.stderr)
        return 2
    state = {"all": plugins, "keep": keep, "suspects": suspects, "round": 1, "previous_off": [], "history": []}
    state["commands"] = round_commands(state)
    save(path, state)
    print(describe(state))
    return 0


def cmd_answer(answer: str, path: Path) -> int:
    state = load(path)
    s = state["suspects"]
    if len(s) <= 1:
        print(describe(state))
        return 1
    testing = state["testing"]
    state["history"].append({"round": state["round"], "active": testing, "result": answer})
    # "bad" = problem still there with only `testing` active -> culprit is in testing
    state["suspects"] = testing if answer == "bad" else [p for p in s if p not in testing]
    state["round"] += 1
    if len(state["suspects"]) <= 1:
        state["commands"] = []
        save(path, state)
        print(describe(state))
        return 1
    state["commands"] = round_commands(state)
    save(path, state)
    print(describe(state))
    return 0


def cmd_status(path: Path, as_json: bool) -> int:
    state = load(path)
    print(json.dumps(state, indent=2) if as_json else describe(state))
    return 0


def cmd_restore(path: Path) -> int:
    state = load(path)
    print("wp plugin activate " + " ".join(state["all"]))
    print(f"# then delete {path} when you are done")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--state", default=DEFAULT_STATE, help=f"state file (default {DEFAULT_STATE})")
    p.add_argument("--json", action="store_true", help="JSON output for `status`")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start", help="start a new bisect from a plugin list (text or JSON)")
    s.add_argument("plugins")
    s.add_argument("--keep", nargs="*", help="plugins that must stay active (not suspects)")
    sub.add_parser("good", help="the problem is gone with the current set")
    sub.add_parser("bad", help="the problem still happens with the current set")
    sub.add_parser("status", help="show the current round")
    sub.add_parser("restore", help="print the command that reactivates every plugin")
    args = p.parse_args(argv)
    path = Path(args.state)
    try:
        if args.cmd == "start":
            return cmd_start(args, path)
        if args.cmd in ("good", "bad"):
            return cmd_answer(args.cmd, path)
        if args.cmd == "status":
            return cmd_status(path, args.json)
        return cmd_restore(path)
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
