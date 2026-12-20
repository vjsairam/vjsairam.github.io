#!/usr/bin/env python3
"""Load every page in Chromium and run all explorer scenarios; fail on any script error.

Usage: browser_check.py BASE_URL   (the site served locally, e.g. http://127.0.0.1:8765)
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SWEEP = """() => {
  const f = document.getElementById('controls');
  const out = [];
  for (const task of ['classification', 'structured-extraction'])
  for (const vol of [0, 1, 2, 3, 4]) for (const size of ['short', 'medium'])
  for (const util of ['low', 'typical', 'high']) for (const costs of ['a', 'low', 'typical', 'high'])
  for (const priv of [false, true]) {
    f.querySelector(`input[name=task][value="${task}"]`).checked = true;
    f.elements.volume.value = vol; f.elements.size.value = size; f.elements.util.value = util;
    f.elements.costs.value = costs; f.elements.private.checked = priv;
    f.dispatchEvent(new Event('input'));
    const text = document.getElementById('verdict').textContent + ' ' + document.querySelector('.versus').textContent;
    out.push([task, vol, size, util, costs, priv, text]);
  }
  return out;
}"""


def check_cost(page, failures):
    for clusters, days in [(10, 30), (25, 30), (50, 30), (100, 30), (1, 1),
                           (0, 30), (5, 0), (100000, 366)]:
        page.fill("#clusters", str(clusters))
        page.fill("#days", str(days))
        hours = clusters * days * 24
        expected = [f"{hours:,}", f"${hours / 10:,.2f}".rstrip("0").rstrip("."),
                    f"${hours * 6 / 10:,.2f}".rstrip("0").rstrip("."), f"${hours // 2:,}"]
        values = [page.text_content("#" + key) for key in ("hours", "standard", "extended", "extra")]
        if not page.is_visible("#totals") or values != expected:
            failures.append(f"calculator {clusters} x {days}: {values} != {expected}")
    for key, bad in [("clusters", "100001"), ("days", "367"), ("clusters", "-1"),
                     ("days", "0.5"), ("clusters", ""), ("days", "")]:
        page.fill("#" + key, bad)
        if page.is_visible("#totals") or not page.is_visible("#error"):
            failures.append(f"calculator accepted invalid {key} {bad!r}")
        page.fill("#" + key, "1")
        if not page.is_visible("#totals"):
            failures.append(f"calculator failed to recover after {key} {bad!r}")


def main() -> int:
    base = sys.argv[1].rstrip("/")
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        site = Path(__file__).resolve().parent.parent
        paths = {"/" + p.relative_to(site).as_posix().removesuffix("index.html")
                 for p in site.rglob("index.html")}
        linked = set()
        for path in sorted(paths):
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            response = page.goto(base + path)
            if not response.ok or page.locator("h1").count() != 1:
                failures.append(f"{path}: HTTP {response.status} or missing main heading")
            page.evaluate("document.fonts.ready")
            linked.update(page.eval_on_selector_all("a[href]", """links => links
                .filter(a => a.origin === location.origin).map(a => a.pathname)"""))
            if path == "/eks-cost/":
                check_cost(page, failures)
            if path == "/" or path.startswith("/assessment/") or path == "/services/":
                link = page.locator(".button").first.get_attribute("href")
                if not link.startswith("mailto:sai@vjsairam.com?subject="):
                    failures.append(f"{path}: missing inquiry link")
            if path == "/explorer/":
                page.wait_for_function("document.getElementById('verdict').textContent.trim().length > 0")
                results = page.evaluate(SWEEP)
                bad = [r for r in results if not r[6].strip() or "undefined" in r[6] or "NaN" in r[6]]
                failures += [f"explorer scenario {r[:6]} rendered: {r[6][:80]!r}" for r in bad]
                print(f"explorer: {len(results)} scenarios, {len(bad)} bad")
            if path == "/dashboard/":
                page.wait_for_function("window.Chart && Object.keys(Chart.instances).length === 3")
                drawn = page.evaluate("Object.values(Chart.instances).filter(chart => chart.width > 0).length")
                if drawn != 3:
                    failures.append(f"dashboard drew {drawn} of 3 charts")
                print(f"dashboard: {drawn} charts drawn")
            if path == "/notes/vllm-startup/":
                segments = page.evaluate("() => document.querySelectorAll('#timeline .seg').length")
                if segments != 2:
                    failures.append(f"startup timeline drew {segments} of 2 segments")
                print(f"startup note: {segments} timeline segments drawn")
            for width in [1280, 390, 320]:
                page.set_viewport_size({"width": width, "height": 800})
                # Allow the timeline and responsive charts to redraw after a resize.
                page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(done))))")
                if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    failures.append(f"{path}: horizontal overflow at {width}px")
                if path == "/" and page.locator(".actions .button").bounding_box()["y"] > 600:
                    failures.append(f"home: inquiry link too far down at {width}px")
            failures += [f"{path}: {e}" for e in errors]
            page.close()
        failures.extend(f"no internal link to {path}" for path in paths - linked)
        print(f"{len(paths)} pages at desktop and mobile widths, {len(failures)} failures")
        browser.close()
    for failure in failures:
        print(failure)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
