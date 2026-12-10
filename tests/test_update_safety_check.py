import json

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "update-safety-check", "update_plan.py"
up = load_script(SKILL, SCRIPT)


def test_change_level():
    assert up.change_level("8.9.3", "9.0.0") == "major"
    assert up.change_level("5.9.8", "5.10.0") == "minor"
    assert up.change_level("1.6.6", "1.6.7") == "patch"
    assert up.change_level("", "1.0") == "unknown"
    assert up.change_level("21.3", "21.4") == "minor"


def test_category():
    assert up.plugin_category("shop-checkout-pro") == "e-commerce or payments"
    assert up.plugin_category("contact-forms-lite") == "forms with stored entries"
    assert up.plugin_category("classic-editor") == ""


def test_plan_order_and_risk():
    items = up.items_from(str(FIXTURES / "plugins.json"), "plugin")
    items += up.items_from(str(FIXTURES / "themes.json"), "theme")
    items += up.core_items(str(FIXTURES / "core.json"), "6.8.3")
    ordered = up.plan(items)
    names = [i["name"] for i in ordered]
    assert "seo-tools" not in names  # no update available
    assert names[-1] == "wordpress"  # major core release last
    by = {i["name"]: i for i in ordered}
    assert by["classic-editor"]["risk"] == "low"
    assert by["old-slider"]["risk"] == "low" and "inactive" in by["old-slider"]["reasons"][-1]
    assert by["shop-checkout-pro"]["risk"] == "high"
    assert by["studio"]["risk"] == "medium"  # parent theme, patch
    assert by["wordpress"]["risk"] == "high" and by["wordpress"]["command"].startswith("wp core update")
    # every high-risk item gets its own batch
    highs = [i["batch"] for i in ordered if i["risk"] == "high"]
    assert len(highs) == len(set(highs))


def test_core_security_release_first():
    items = up.core_items(str(FIXTURES / "core.json"), "6.9.0")
    ordered = up.plan(items + up.items_from(str(FIXTURES / "plugins.json"), "plugin"))
    assert ordered[0]["name"] == "wordpress" and ordered[0]["level"] == "patch"


def test_cli_text_and_json():
    r = run_script(
        SKILL,
        SCRIPT,
        "--plugins",
        str(FIXTURES / "plugins.json"),
        "--core",
        str(FIXTURES / "core.json"),
        "--core-version",
        "6.8.3",
    )
    assert r.returncode == 1
    assert "| 1 | plugin | classic-editor |" in r.stdout and "High risk" in r.stdout
    assert "wp plugin update shop-checkout-pro" in r.stdout
    r = run_script(SKILL, SCRIPT, "--themes", str(FIXTURES / "themes.json"), "--json")
    assert r.returncode == 0 and json.loads(r.stdout)[0]["name"] == "studio"


def test_cli_nothing_and_errors(tmp_path):
    empty = tmp_path / "p.json"
    empty.write_text("[]")
    r = run_script(SKILL, SCRIPT, "--plugins", str(empty))
    assert r.returncode == 0 and "Nothing to update" in r.stdout
    assert run_script(SKILL, SCRIPT).returncode == 2
    assert run_script(SKILL, SCRIPT, "--plugins", str(tmp_path / "missing.json")).returncode == 2
    assert run_script(SKILL, SCRIPT, "--core", str(empty)).returncode == 0
