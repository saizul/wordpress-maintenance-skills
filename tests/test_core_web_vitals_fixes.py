import json

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "core-web-vitals-fixes", "psi_report.py"
psi = load_script(SKILL, SCRIPT)
PSI = FIXTURES / "psi-mobile.json"


def test_summary():
    s = psi.summarise(json.loads(PSI.read_text()), 6)
    assert s["performance_score"] == 41 and s["form_factor"] == "mobile"
    assert s["field_page"]["LCP"] == {"p75": 4600, "rating": "poor"}
    assert s["field_page"]["CLS"]["p75"] == 0.18 and s["field_page"]["CLS"]["rating"] == "needs improvement"
    assert s["field_origin"]["CLS"]["rating"] == "good"
    assert s["lab"]["TBT"]["rating"] == "poor"
    assert s["passes"] is False and s["basis"] == "page field data"


def test_opportunities_sorted_and_mapped():
    s = psi.summarise(json.loads(PSI.read_text()), 10)
    ids = [o["id"] for o in s["opportunities"]]
    assert ids[0] == "server-response-time" and ids[1] == "render-blocking-resources"
    assert "uses-text-compression" not in ids and "font-display" not in ids  # passing / not applicable
    lazy = next(o for o in s["opportunities"] if o["id"] == "lcp-lazy-loaded")
    assert "hero.jpg" in lazy["examples"][0]
    third = next(o for o in s["opportunities"] if o["id"] == "third-party-summary")
    assert third["savings_ms"] == 420


def test_rating_thresholds():
    assert psi.rate(2500, 2500, 4000) == "good"
    assert psi.rate(2501, 2500, 4000) == "needs improvement"
    assert psi.rate(4001, 2500, 4000) == "poor"


def test_lab_only_and_origin_fallback():
    data = json.loads(PSI.read_text())
    data.pop("loadingExperience")
    s = psi.summarise(data, 3)
    assert s["basis"].startswith("origin field data")
    data.pop("originLoadingExperience")
    s = psi.summarise(data, 3)
    assert s["basis"].startswith("lab data only") and s["passes"] is False


def test_cli(tmp_path):
    r = run_script(SKILL, SCRIPT, str(PSI))
    assert r.returncode == 1
    assert "Core Web Vitals: FAIL (page field data)" in r.stdout
    assert "LCP 4.6 s (poor)" in r.stdout and "WordPress fix:" in r.stdout
    r = run_script(SKILL, SCRIPT, "-", "--json", "--top", "2", stdin=PSI.read_text())
    assert len(json.loads(r.stdout)["opportunities"]) == 2
    good = tmp_path / "good.json"
    good.write_text(
        json.dumps(
            {
                "loadingExperience": {
                    "metrics": {
                        "LARGEST_CONTENTFUL_PAINT_MS": {"percentile": 1800},
                        "CUMULATIVE_LAYOUT_SHIFT_SCORE": {"percentile": 2},
                        "INTERACTION_TO_NEXT_PAINT": {"percentile": 120},
                    }
                },
                "lighthouseResult": {},
            }
        )
    )
    assert run_script(SKILL, SCRIPT, str(good)).returncode == 0
    err = tmp_path / "err.json"
    err.write_text(json.dumps({"error": {"message": "API key not valid"}}))
    assert run_script(SKILL, SCRIPT, str(err)).returncode == 2
    assert run_script(SKILL, SCRIPT, str(tmp_path / "missing.json")).returncode == 2
