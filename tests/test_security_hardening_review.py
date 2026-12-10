import json
import os

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "security-hardening-review", "wp_config_check.py"
wc = load_script(SKILL, SCRIPT)


def codes(name):
    return {f["code"]: f for f in wc.check((FIXTURES / name).read_text())}


def test_bad_config():
    c = codes("wp-config-bad.php")
    for code in ("salts-missing", "debug-display", "db-root", "db-password-empty"):
        assert c[code]["level"] == "high", code
    assert "LOGGED_IN_SALT" in c["salts-missing"]["message"]  # commented-out define is ignored
    assert "AUTH_KEY" in c["salts-missing"]["message"]
    for code in ("salts-short", "salts-duplicate", "debug-log-public", "file-edit", "ssl-admin", "auto-updates-off"):
        assert code in c, code
    assert c["table-prefix"]["level"] == "low"
    assert c["environment"]["level"] == "info"


def test_good_config():
    assert codes("wp-config-good.php") == {}


def test_parse_values():
    d, prefix = wc.parse("define('WP_DEBUG', true); define(\"A\", 'x''y'); $table_prefix = 'abc_';")
    assert d["WP_DEBUG"] == "true" and prefix == "abc_"


def test_debug_display_off_is_fine():
    php = "define('WP_DEBUG', true); define('WP_DEBUG_DISPLAY', false); define('DISALLOW_FILE_EDIT', true);"
    c = {f["code"] for f in wc.check(php)}
    assert "debug-display" not in c and "file-edit" not in c


def test_world_readable_mode():
    c = {f["code"] for f in wc.check((FIXTURES / "wp-config-good.php").read_text(), 0o100644)}
    assert c == {"config-world-readable"}


def test_cli_never_prints_secrets(tmp_path):
    good = tmp_path / "wp-config.php"
    good.write_text((FIXTURES / "wp-config-good.php").read_text())
    os.chmod(good, 0o600)
    r = run_script(SKILL, SCRIPT, str(good))
    assert r.returncode == 0 and "0 finding(s)" in r.stdout
    bad = run_script(SKILL, SCRIPT, str(FIXTURES / "wp-config-bad.php"), "--json")
    assert bad.returncode == 1
    text = bad.stdout
    assert "Ab3$kLm9" not in text and "put your unique phrase" not in text
    assert json.loads(text)["findings"][0]["level"] == "high"
    assert "example-not-a-real-password" not in run_script(SKILL, SCRIPT, str(FIXTURES / "wp-config-good.php")).stdout
    assert run_script(SKILL, SCRIPT, str(tmp_path / "missing.php")).returncode == 2
