#!/usr/bin/env python3
"""Summarise a PageSpeed Insights (API v5) JSON result into Core Web Vitals and WordPress fixes.

Reads the JSON you get from
    curl -s "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=https://example.com/&strategy=mobile" > psi.json
and prints:

- field data (real Chrome users, 75th percentile) for LCP, INP and CLS, page and origin level,
  rated good / needs improvement / poor with Google's thresholds
- lab data from Lighthouse (performance score, LCP, TBT, CLS)
- the failing Lighthouse audits that matter most, each with the usual WordPress fix

Field data decides whether a page passes Core Web Vitals; lab data helps find the cause.
Offline and read-only (the script never calls the API).

Exit codes: 0 = field data passes (or no field data and lab LCP/CLS are good), 1 = fails, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# metric key -> (label, good threshold, poor threshold, scale)
FIELD = {
    "LARGEST_CONTENTFUL_PAINT_MS": ("LCP", 2500, 4000, "ms"),
    "INTERACTION_TO_NEXT_PAINT": ("INP", 200, 500, "ms"),
    "CUMULATIVE_LAYOUT_SHIFT_SCORE": ("CLS", 0.1, 0.25, "cls"),
}
LAB = {
    "largest-contentful-paint": ("LCP", 2500, 4000),
    "total-blocking-time": ("TBT", 200, 600),
    "cumulative-layout-shift": ("CLS", 0.1, 0.25),
}

#: Lighthouse audit or insight id -> (affects, WordPress fix)
FIXES = {
    "server-response-time": (
        "LCP",
        "Slow server (TTFB): enable full-page caching, an object cache (Redis), and check slow plugins/queries; upgrade PHP",
    ),
    "document-latency-insight": ("LCP", "Slow first response: page cache, CDN HTML caching, fewer redirects"),
    "redirects": ("LCP", "Remove redirect hops: link straight to the final URL (https, www, trailing slash)"),
    "render-blocking-resources": (
        "LCP",
        "Defer non-critical JS, inline critical CSS, load fonts with font-display: swap; a performance plugin can do this per page",
    ),
    "render-blocking-insight": (
        "LCP",
        "Defer non-critical JS, inline critical CSS, load fonts with font-display: swap",
    ),
    "prioritize-lcp-image": ("LCP", "Preload the hero image and add fetchpriority=high; do not lazy-load it"),
    "lcp-lazy-loaded": ("LCP", "The LCP image is lazy-loaded: exclude the first image from lazy loading"),
    "lcp-discovery-insight": (
        "LCP",
        "Make the LCP image discoverable in the HTML (not a CSS background or slider JS), fetchpriority=high, no lazy-load",
    ),
    "uses-optimized-images": ("LCP", "Compress images (WebP/AVIF) and serve the right size"),
    "modern-image-formats": ("LCP", "Serve WebP or AVIF (image optimisation plugin or CDN)"),
    "uses-responsive-images": ("LCP", "Use srcset sizes; avoid full-size images in small containers"),
    "image-delivery-insight": ("LCP", "Compress and resize images; serve WebP/AVIF with correct srcset"),
    "offscreen-images": ("LCP", "Lazy-load images below the fold (WordPress does this by default for content images)"),
    "unused-css-rules": (
        "LCP",
        "Remove unused CSS: disable page-builder widgets you do not use, load plugin CSS only where needed",
    ),
    "unused-javascript": (
        "INP",
        "Remove unused JS: unload plugin scripts on pages that do not need them, fewer sliders and widgets",
    ),
    "unminified-css": ("LCP", "Minify CSS (performance plugin or CDN)"),
    "unminified-javascript": ("INP", "Minify JS (performance plugin or CDN)"),
    "uses-text-compression": ("LCP", "Enable gzip or Brotli on the server or CDN"),
    "uses-long-cache-ttl": (
        "LCP",
        "Set long cache headers for static files (expires/Cache-Control in nginx or the CDN)",
    ),
    "cache-insight": ("LCP", "Set long cache headers for static files"),
    "font-display": ("CLS", "Add font-display: swap and preload the main font; self-host Google Fonts"),
    "font-display-insight": ("CLS", "Add font-display: swap and preload the main font"),
    "unsized-images": ("CLS", "Give every image width and height attributes (or aspect-ratio in CSS)"),
    "layout-shift-elements": ("CLS", "Reserve space for banners, ads, embeds and cookie notices"),
    "cls-culprits-insight": (
        "CLS",
        "Reserve space for late content (ads, embeds, banners), size images, avoid injecting content above existing content",
    ),
    "total-blocking-time": (
        "INP",
        "Less JavaScript on load: delay third-party scripts (chat, pixels, tag managers) until interaction",
    ),
    "bootup-time": ("INP", "Reduce JS execution: remove heavy plugins, delay third-party scripts"),
    "mainthread-work-breakdown": (
        "INP",
        "Reduce main-thread work: fewer scripts, simpler DOM, avoid large page-builder layouts",
    ),
    "third-party-summary": ("INP", "Delay or remove third-party scripts (chat widgets, pixels, embeds)"),
    "third-parties-insight": ("INP", "Delay or remove third-party scripts (chat widgets, pixels, embeds)"),
    "dom-size": ("INP", "Smaller DOM: fewer nested page-builder sections, paginate long lists"),
    "dom-size-insight": ("INP", "Smaller DOM: fewer nested page-builder sections, paginate long lists"),
    "legacy-javascript": ("INP", "Drop old polyfills: update the theme and plugins"),
    "long-tasks": ("INP", "Break up long JavaScript tasks; delay non-essential scripts"),
}


def rate(value: float, good: float, poor: float) -> str:
    if value <= good:
        return "good"
    if value <= poor:
        return "needs improvement"
    return "poor"


def field_metrics(block: dict | None) -> dict:
    out = {}
    for key, (label, good, poor, scale) in FIELD.items():
        m = (block or {}).get("metrics", {}).get(key)
        if not m or "percentile" not in m:
            continue
        value = m["percentile"] / 100 if scale == "cls" else m["percentile"]
        out[label] = {"p75": value, "rating": rate(value, good, poor)}
    return out


def lab_metrics(lh: dict) -> dict:
    audits = lh.get("audits", {})
    out = {}
    for key, (label, good, poor) in LAB.items():
        a = audits.get(key)
        if a and a.get("numericValue") is not None:
            v = a["numericValue"]
            out[label] = {"value": round(v, 3) if label == "CLS" else round(v), "rating": rate(v, good, poor)}
    return out


def savings(audit: dict) -> float:
    d = audit.get("details") or {}
    ms = d.get("overallSavingsMs") or 0
    ms = max(ms, sum(v for v in (audit.get("metricSavings") or {}).values() if isinstance(v, (int, float))))
    return float(ms)


def opportunities(lh: dict, top: int) -> list[dict]:
    found = []
    for aid, (metric, fix) in FIXES.items():
        a = lh.get("audits", {}).get(aid)
        if not a:
            continue
        score = a.get("score")
        if score is None or score >= 0.9:
            continue
        items = [
            i.get("url") or i.get("node", {}).get("snippet", "") for i in (a.get("details") or {}).get("items", [])
        ]
        found.append(
            {
                "id": aid,
                "title": a.get("title", aid),
                "metric": metric,
                "score": score,
                "savings_ms": savings(a),
                "display": a.get("displayValue", ""),
                "fix": fix,
                "examples": [i for i in items if i][:3],
            }
        )
    found.sort(key=lambda f: (-f["savings_ms"], f["score"]))
    return found[:top]


def summarise(data: dict, top: int) -> dict:
    lh = data.get("lighthouseResult", {})
    page = field_metrics(data.get("loadingExperience"))
    origin = field_metrics(data.get("originLoadingExperience"))
    lab = lab_metrics(lh)
    perf = (lh.get("categories", {}).get("performance") or {}).get("score")
    field = page or origin
    if field:
        passed = all(field.get(k, {}).get("rating") == "good" for k in ("LCP", "INP", "CLS") if k in field)
        basis = "page field data" if page else "origin field data (not enough data for this page)"
    else:
        passed = all(lab.get(k, {}).get("rating") == "good" for k in ("LCP", "CLS") if k in lab)
        basis = "lab data only (no field data: low traffic or new page)"
    return {
        "url": lh.get("finalUrl") or lh.get("requestedUrl") or data.get("id"),
        "form_factor": (lh.get("configSettings") or {}).get("formFactor", "?"),
        "performance_score": round(perf * 100) if isinstance(perf, (int, float)) else None,
        "field_page": page,
        "field_origin": origin,
        "lab": lab,
        "passes": passed,
        "basis": basis,
        "opportunities": opportunities(lh, top),
    }


def fmt(label: str, v: float) -> str:
    return f"{v:.2f}" if label == "CLS" else f"{v / 1000:.1f} s" if v >= 1000 else f"{v:.0f} ms"


def render(s: dict) -> str:
    lines = [f"{s['url']} ({s['form_factor']}), Lighthouse performance {s['performance_score']}"]
    for title, block in (("Field, this page", s["field_page"]), ("Field, whole origin", s["field_origin"])):
        if block:
            parts = [f"{k} {fmt(k, v['p75'])} ({v['rating']})" for k, v in block.items()]
            lines.append(f"{title} (p75): " + ", ".join(parts))
    if s["lab"]:
        lines.append("Lab: " + ", ".join(f"{k} {fmt(k, v['value'])} ({v['rating']})" for k, v in s["lab"].items()))
    lines.append(f"Core Web Vitals: {'PASS' if s['passes'] else 'FAIL'} ({s['basis']})")
    if s["opportunities"]:
        lines.append("")
        lines.append("Fix first:")
        for i, o in enumerate(s["opportunities"], 1):
            save = f", saves ~{o['savings_ms'] / 1000:.1f} s" if o["savings_ms"] else ""
            lines.append(f"{i}. [{o['metric']}] {o['title']}{save}")
            lines.append(f"   WordPress fix: {o['fix']}")
            for ex in o["examples"]:
                lines.append(f"   - {ex[:120]}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("psi_json", help="PageSpeed Insights API v5 JSON file, or - for stdin")
    p.add_argument("--top", type=int, default=6, help="number of fixes to show (default 6)")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    try:
        text = sys.stdin.read() if args.psi_json == "-" else Path(args.psi_json).read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if "error" in data:
        print(f"error: the API returned an error: {data['error'].get('message', data['error'])}", file=sys.stderr)
        return 2
    s = summarise(data, args.top)
    print(json.dumps(s, indent=2) if args.json else render(s))
    return 0 if s["passes"] else 1


if __name__ == "__main__":
    sys.exit(main())
