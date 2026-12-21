#!/usr/bin/env python3
"""
Turn a deals run into the files the site needs:
  data/deals.json   trimmed feed the page reads
  sitemap.xml       every page, so search engines see them
  robots.txt        allow all + point to the sitemap
  index.html        a card for the new page (added once)

  python3 build_site.py --site ../site
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_URL = "https://adawat-tools.github.io/adawat/"

PAGES = [
    ("", "1.0", "weekly"),
    ("portfolio/", "0.8", "monthly"),
    ("shop/", "0.6", "monthly"),
    ("tools/image-compress.html", "0.9", "monthly"),
    ("tools/image-convert.html", "0.9", "monthly"),
    ("tools/json-formatter.html", "0.9", "monthly"),
    ("tools/daily-puzzle.html", "0.9", "monthly"),
    ("tools/privacy-toolkit.html", "0.9", "monthly"),
    ("tools/metronome.html", "0.9", "monthly"),
    ("tools/calories.html", "0.9", "monthly"),
    ("tools/invoice.html", "0.9", "monthly"),
    ("tools/text-adventure.html", "0.9", "monthly"),
    ("tools/citations.html", "0.9", "monthly"),
    ("tools/qr-label.html", "0.9", "monthly"),
    ("tools/dev-templates.html", "0.9", "monthly"),
    ("tools/prices.html", "0.9", "daily"),
    ("tools/care-guide.html", "0.9", "monthly"),
    ("tools/deals.html", "0.9", "daily"),
]

CARD = """    <a class="card" href="tools/deals.html">
      <div class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h18"/><path d="M6 7l1 12h10l1-12"/><path d="M9 7a3 3 0 0 1 6 0"/></svg></div>
      <h3 data-ar="فاحص الخصم الحقيقي" data-en="Real discount checker">فاحص الخصم الحقيقي</h3>
      <p data-ar="احسب الخصم الحقيقي على أي سعر واعرف إذا السعر القديم مرفوع، مع عروض اترصدت يوميًا من أمازون مصر وبي تك." data-en="Work out the real discount on any price, see if the old price was inflated, and browse deals we tracked daily at Amazon Egypt and B.TECH.">احسب الخصم الحقيقي على أي سعر واعرف إذا السعر القديم مرفوع، مع عروض اترصدت يوميًا من أمازون مصر وبي تك.</p>
      <div class="spec" data-ar="عروض وأسعار" data-en="Deals and prices">عروض وأسعار</div>
    </a>
"""


def feed_for_site(full):
    keep = {k: full[k] for k in ("generated_at", "currency", "stats") if k in full}
    keep["deals"] = [
        {k: d[k] for k in ("id", "store", "store_name", "title", "url", "image",
                           "price", "list_price", "off_pct", "status",
                           "first_seen", "history_days", "checked_at")}
        for d in full.get("deals", [])
    ]
    return keep


def scan_pages(site):
    """Every page on the site, so a new tool shows up in the sitemap without editing a list.

    Local files first, then every link the index points at (the index is the
    site's own map, so pages that live only on the server are still listed).
    """
    pages, seen = [], set()

    def add(path):
        if path in seen or path.startswith(("http", "#", "mailto:")):
            return
        seen.add(path)
        prio, freq = ("0.9", "daily") if "deals" in path else ("0.9", "monthly")
        if path == "":
            prio, freq = "1.0", "weekly"
        pages.append((path, prio, freq))

    add("")
    for dirpath, _dirs, files in os.walk(site):
        rel_dir = os.path.relpath(dirpath, site)
        if rel_dir.startswith(("template", ".git", "data", "assets")):
            continue
        for fn in sorted(files):
            if not fn.endswith(".html") or (rel_dir == "." and fn == "index.html"):
                continue
            add((fn if rel_dir == "." else os.path.join(rel_dir, fn)).replace(os.sep, "/"))

    idx = os.path.join(site, "index.html")
    if os.path.exists(idx):
        html = open(idx, encoding="utf-8").read()
        for href in re.findall(r'href="([^"#?]+)', html):
            href = href.strip()
            if href.endswith("index.html"):
                href = href[: -len("index.html")]
            if href.startswith("./"):
                href = href[2:]
            if not href or href.startswith(("http", "mailto:", "data:")):
                continue
            if href.endswith(".html") or href.endswith("/"):
                add(href)
    return pages


def write_sitemap(site, lastmod):
    rows = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, prio, freq in scan_pages(site):
        rows += ["  <url>",
                 f"    <loc>{SITE_URL}{path}</loc>",
                 f"    <lastmod>{lastmod}</lastmod>",
                 f"    <changefreq>{freq}</changefreq>",
                 f"    <priority>{prio}</priority>",
                 "  </url>"]
    rows.append("</urlset>")
    with open(os.path.join(site, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")


def patch_index(site):
    p = os.path.join(site, "index.html")
    if not os.path.exists(p):
        print("no index.html to patch")
        return False
    html = open(p, encoding="utf-8").read()
    if "tools/deals.html" in html:
        print("index already links the page")
        return False
    anchor = '    <a class="card" href="tools/prices.html">'
    if anchor not in html:
        print("card anchor not found, index untouched")
        return False
    html = html.replace(anchor, CARD + anchor, 1)
    open(p, "w", encoding="utf-8").write(html)
    print("index card added")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=os.path.join(ROOT, "..", "site"))
    a = ap.parse_args()
    site = os.path.abspath(a.site)
    full = json.load(open(os.path.join(ROOT, "data", "deals.json"), encoding="utf-8"))
    os.makedirs(os.path.join(site, "data"), exist_ok=True)
    feed = feed_for_site(full)
    with open(os.path.join(site, "data", "deals.json"), "w", encoding="utf-8") as f:
        json.dump(feed, f, ensure_ascii=False, separators=(",", ":"))
    lastmod = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    write_sitemap(site, lastmod)
    with open(os.path.join(site, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: " + SITE_URL + "sitemap.xml\n")
    patch_index(site)
    print("feed:", len(feed["deals"]), "deals,", os.path.getsize(os.path.join(site, "data", "deals.json")), "bytes")


if __name__ == "__main__":
    main()
