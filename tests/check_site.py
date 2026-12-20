#!/usr/bin/env python3
"""Static checks for the site: data files parse, local links resolve, no em dashes in copy."""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
EM_DASH = chr(0x2014)
TEXT = [p for p in SITE.rglob("*") if p.suffix in {".html", ".js", ".css", ".py", ".json", ".xml"}
        and ".git" not in p.parts and "fonts" not in p.parts]


def main() -> int:
    problems = []
    for path in SITE.glob("*/data.json"):
        try:
            json.loads(path.read_text())
        except ValueError as exc:
            problems.append(f"{path.relative_to(SITE)}: invalid JSON ({exc})")
    for path in TEXT:
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if EM_DASH in line:
                problems.append(f"{path.relative_to(SITE)}:{number}: em dash")
    domain = "https://vjsairam.com/"
    pages = list(SITE.rglob("index.html"))
    urls = {domain + page.relative_to(SITE).as_posix().removesuffix("index.html") for page in pages}
    sitemap = ET.parse(SITE / "sitemap.xml")
    locations = [loc.text for loc in sitemap.findall(".//{*}loc")]
    if sorted(urls) != sorted(locations):
        problems.append("Sitemap must list each page exactly once")
    if f"Sitemap: {domain}sitemap.xml" not in (SITE / "robots.txt").read_text():
        problems.append("Missing sitemap in robots.txt")
    feed = ET.parse(SITE / "notes/feed.xml")
    posts = {domain + f"notes/{page.parent.name}/" for page in SITE.glob("notes/*/index.html")}
    if sorted(posts) != sorted(item.text for item in feed.findall("./channel/item/link")):
        problems.append("RSS feed must list each engineering note exactly once")
    for page in pages:
        canonical = domain + page.relative_to(SITE).as_posix().removesuffix("index.html")
        html = page.read_text()
        if html.count(f'<link rel="canonical" href="{canonical}">') != 1:
            problems.append(f"{page.relative_to(SITE)}: wrong canonical URL")
        if '<meta name="description" content="' not in html or '<title>' not in html:
            problems.append(f"{page.relative_to(SITE)}: missing search metadata")
        for ref, fragment in re.findall(r'href="([^"#?]*)#([^"]+)"', html):
            if ref.startswith("https:"):
                continue
            target = (page.parent / ref).resolve() if ref else page
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file() or f'id="{fragment}"' not in target.read_text():
                problems.append(f"{page.relative_to(SITE)}: missing target {ref}#{fragment}")
    for page in SITE.rglob("*.html"):
        for ref in re.findall(r'(?:href|src)="([^"#?]+)', page.read_text()):
            if re.match(r"^(https?:|mailto:)", ref):
                continue
            target = (page.parent / ref).resolve()
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                problems.append(f"{page.relative_to(SITE)}: broken link {ref}")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
