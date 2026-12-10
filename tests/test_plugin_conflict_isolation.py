import json

from conftest import FIXTURES, run_script

SKILL, SCRIPT = "plugin-conflict-isolation", "plugin_bisect.py"


def run(state, *args):
    return run_script(SKILL, SCRIPT, "--state", str(state), *args)


def simulate(tmp_path, culprit, keep=()):
    """Answer each round like a real test would and return the culprit found."""
    state = tmp_path / "s.json"
    args = ["start", str(FIXTURES / "active.txt")]
    if keep:
        args += ["--keep", *keep]
    r = run(state, *args)
    assert r.returncode == 0, r.stderr
    for _ in range(10):
        data = json.loads(state.read_text())
        answer = "bad" if culprit in data["testing"] else "good"
        r = run(state, answer)
        if r.returncode == 1:
            return r.stdout, json.loads(state.read_text())
    raise AssertionError("did not finish")


def test_finds_each_plugin(tmp_path):
    plugins = (FIXTURES / "active.txt").read_text().split()
    for i, culprit in enumerate(plugins):
        (tmp_path / str(i)).mkdir()
        out, data = simulate(tmp_path / str(i), culprit)
        assert f"Culprit: {culprit}" in out
        assert len(data["history"]) <= 4  # 12 plugins -> at most 4 rounds


def test_keep_is_never_deactivated(tmp_path):
    state = tmp_path / "s.json"
    r = run(state, "start", str(FIXTURES / "active.txt"), "--keep", "shop-checkout-pro")
    assert "shop-checkout-pro" not in r.stdout.split("Run:")[1]
    data = json.loads(state.read_text())
    assert "shop-checkout-pro" not in data["suspects"]


def test_status_restore_json_input(tmp_path):
    state = tmp_path / "s.json"
    plugins = tmp_path / "p.json"
    plugins.write_text(
        json.dumps(
            [{"name": "a", "status": "active"}, {"name": "b", "status": "inactive"}, {"name": "c", "status": "active"}]
        )
    )
    r = run(state, "start", str(plugins))
    assert r.returncode == 0
    assert "Round 1: 2 suspects" in run(state, "status").stdout
    assert json.loads(run_script(SKILL, SCRIPT, "--state", str(state), "--json", "status").stdout)["all"] == ["a", "c"]
    assert run(state, "restore").stdout.startswith("wp plugin activate a c")
    r = run(state, "good")
    assert r.returncode == 1 and "Culprit: c" in r.stdout
    assert run(state, "good").returncode == 1  # already finished


def test_no_culprit_and_errors(tmp_path):
    state = tmp_path / "s.json"
    plugins = tmp_path / "p.txt"
    plugins.write_text("a\n")
    assert run(state, "start", str(plugins), "--keep", "a").returncode == 2
    assert run(tmp_path / "none.json", "good").returncode != 0
    plugins.write_text("a\nb\n")
    run(state, "start", str(plugins))
    data = json.loads(state.read_text())
    data["suspects"] = []
    state.write_text(json.dumps(data))
    assert "No single plugin" in run(state, "status").stdout
    assert run(state, "start", str(tmp_path / "missing.txt")).returncode == 2
