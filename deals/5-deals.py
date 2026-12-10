#!/usr/bin/env python3
"""
صائد العروض — deal hunter for Egypt. Zero cost, no login, no paid API.

Sources (public pages that render server-side, verified working):
  * amazon.eg goldbox  — the page embeds a JSON catalogue of the day's deals
  * btech.com home     — product cards carry current + previous price

Engine: keeps its own price history in data/history.json, so a "discount" is
only published when the claimed old price is not inflated and the price is a
real low against what we have seen ourselves.

  python3 deals.py run [--min-pct 15] [--max-items 40]
  python3 deals.py report
"""
import argparse
import gzip
import io
import json
import os
import re
import statistics
import time
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "out")
HISTORY = os.path.join(DATA, "history.json")
DEALS = os.path.join(DATA, "deals.json")

CAIRO = timezone(timedelta(hours=2))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

AMAZON_PAGES = [
    "https://www.amazon.eg/gp/goldbox",
    "https://www.amazon.eg/gp/goldbox?deals-widget=%7B%22version%22%3A1%2C%22type%22%3A%22dealsshoveler%22%2C%22categoryId%22%3A%221802237031%22%7D",
    "https://www.amazon.eg/gp/goldbox?deals-widget=%7B%22version%22%3A1%2C%22type%22%3A%22dealsshoveler%22%2C%22categoryId%22%3A%221802255031%22%7D",
]
BTECH_PAGES = ["https://btech.com/ar"]


# ---------------------------------------------------------------- fetching
def fetch(url, timeout=25, tries=2):
    last = None
    for n in range(tries):
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "ar-EG,ar;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip",
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
                return raw.decode("utf-8", "ignore"), r.status
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 + 2 * n)
    return None, last


# ---------------------------------------------------------------- helpers
NUM = re.compile(r"([\d][\d,\.]*)")


def money(text):
    if not text:
        return None
    m = NUM.search(str(text).replace("\u200f", "").replace("\u200e", ""))
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


def strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s)
    for a, b in (("&amp;", "&"), ("&quot;", '"'), ("&#39;", "'"), ("&nbsp;", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s.replace("\u200f", "").replace("\u200e", "")).strip()


# ---------------------------------------------------------------- amazon
def amazon_objects(html):
    """Yield every embedded product object that carries a link and a price."""
    dec = json.JSONDecoder()
    seen = set()
    for m in re.finditer(r'"priceToPay"', html):
        pos = m.start()
        for back in range(1, 6000):
            p = pos - back
            if p < 0:
                break
            if html[p] != "{":
                continue
            try:
                obj, _ = dec.raw_decode(html[p:p + 30000])
            except ValueError:
                continue
            if not isinstance(obj, dict) or "link" not in obj or "price" not in obj:
                continue
            link = obj.get("link") or ""
            if link in seen:
                break
            seen.add(link)
            yield obj
            break


def parse_amazon(html, page_url):
    items = []
    for o in amazon_objects(html):
        link = o.get("link") or ""
        m = re.search(r"/dp/([A-Z0-9]{10})", link)
        if not m:
            continue
        asin = m.group(1)
        price = money((o.get("price") or {}).get("priceToPay", {}).get("price"))
        basis = money((o.get("price") or {}).get("basisPrice", {}).get("price"))
        if not price:
            continue
        badge = ""
        try:
            frags = o["dealBadge"]["label"]["content"]["fragments"]
            badge = " ".join(f.get("text", "") for f in frags).strip()
        except (KeyError, TypeError):
            pass
        state = ""
        try:
            state = o["dealDetails"]["state"]
        except (KeyError, TypeError):
            pass
        if state and state != "AVAILABLE":
            continue
        img = None
        try:
            hi = o["image"]["hiRes"]
            img = f"{hi['baseUrl']}.{hi['extension']}"
        except (KeyError, TypeError):
            try:
                img = o["image"]["lowRes"]["baseUrl"] + ".jpg"
            except (KeyError, TypeError):
                pass
        title = (o.get("title") or "").strip()
        if not title:
            continue
        items.append({
            "store": "amazon_eg",
            "store_name": "أمازون مصر",
            "id": "amazon_eg:" + asin,
            "title": title,
            "url": "https://www.amazon.eg" + link if link.startswith("/") else link,
            "image": img,
            "price": round(price, 2),
            "list_price": round(basis, 2) if basis else None,
            "badge": badge,
            "page": page_url,
        })
    return items


# ---------------------------------------------------------------- btech
def parse_btech(html, page_url):
    items = []
    marker = 'data-testid="product-card-content"'
    positions = [m.start() for m in re.finditer(re.escape(marker), html)]
    for i, p in enumerate(positions):
        seg = html[p:p + 4000]
        cur = re.search(r'data-testid="current-price"[^>]*>([^<]+)<', seg)
        if not cur:
            continue
        price = money(cur.group(1))
        prev = re.search(r'data-testid="previous-price"[^>]*>([^<]+)<', seg)
        list_price = money(prev.group(1)) if prev else None
        link = re.search(r'data-testid="product-card-link"\s+href="([^"]+)"', seg)
        title = re.search(r'data-testid="product-card-title"[^>]*>([^<]+)<', seg)
        if not price or not link or not title:
            continue
        href = link.group(1).replace("&amp;", "&")
        url = "https://btech.com" + href if href.startswith("/") else href
        head = html[max(0, p - 3000):p]
        img = None
        imgs = re.findall(r'src="(https://media\.btech\.com/[^"]+)"', head)
        if imgs:
            img = imgs[-1]
        items.append({
            "store": "btech",
            "store_name": "بي تك",
            "id": "btech:" + href.split("?")[0],
            "title": strip_tags(title.group(1)),
            "url": url,
            "image": img,
            "price": round(price, 2),
            "list_price": round(list_price, 2) if list_price else None,
            "badge": "",
            "page": page_url,
        })
    return items


# ---------------------------------------------------------------- history
def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def record(hist, item, now):
    h = hist.setdefault(item["id"], {"store": item["store"], "title": item["title"],
                                     "url": item["url"], "points": []})
    day = now.strftime("%Y-%m-%d")
    h["title"] = item["title"]
    h["url"] = item["url"]
    if h["points"] and h["points"][-1][0] == day:
        h["points"][-1][1] = item["price"]
        if item.get("list_price"):
            h["points"][-1][2] = item["list_price"]
    else:
        h["points"].append([day, item["price"], item.get("list_price")])
    h["points"] = h["points"][-180:]
    return h


def judge(item, h, min_pct):
    """(status, off_pct, ref_price, ref_source, reasons, history_days)."""
    price, lp = item["price"], item.get("list_price")
    points = h["points"]
    prices = [p[1] for p in points]
    lists = [p[2] for p in points if len(p) > 2 and p[2]]
    reasons = []
    hist_days = len(points)

    if hist_days >= 3 and len(prices) >= 3:
        ref, ref_src = statistics.median(prices), "history"
    else:
        ref, ref_src = (lp or price), "list_price"

    if lp and lp > price:
        off = (lp - price) / lp * 100.0
    elif ref and ref > price:
        off = (ref - price) / ref * 100.0
    else:
        off = 0.0

    # fake-discount filters
    if not lp:
        reasons.append("no_list_price")
    if lp and lp > price * 3.2:
        reasons.append("list_price_absurd")
    if lp and len(lists) >= 3 and lp > statistics.median(lists) * 1.06:
        reasons.append("list_price_raised")
    if len(prices) >= 3:
        low14 = min(p[1] for p in points[-14:])
        if price > low14 * 1.01:
            reasons.append("not_a_new_low")
    if off < min_pct:
        reasons.append("below_threshold")

    if reasons:
        status = "rejected"
    elif hist_days >= 3 and ref_src == "history" and price <= ref * 0.92:
        status = "verified"
    else:
        status = "new"
    return status, round(off, 1), round(ref, 2), ref_src, reasons, hist_days


# ---------------------------------------------------------------- run
def run(min_pct, max_items):
    now = datetime.now(CAIRO)
    hist = load_json(HISTORY, {})
    found, errors = {}, []

    for url in AMAZON_PAGES:
        html, status = fetch(url)
        if not html:
            errors.append({"url": url, "error": str(status)[:160]})
            continue
        items = parse_amazon(html, url)
        if not items:
            errors.append({"url": url, "error": "no products parsed"})
        for it in items:
            found.setdefault(it["id"], it)

    for url in BTECH_PAGES:
        html, status = fetch(url)
        if not html:
            errors.append({"url": url, "error": str(status)[:160]})
            continue
        for it in parse_btech(html, url):
            found.setdefault(it["id"], it)

    results = []
    for it in found.values():
        h = record(hist, it, now)
        status, off, ref, ref_src, reasons, hist_days = judge(it, h, min_pct)
        results.append({
            "id": it["id"], "store": it["store"], "store_name": it["store_name"],
            "title": it["title"], "url": it["url"], "image": it["image"],
            "price": it["price"], "list_price": it["list_price"],
            "badge": it.get("badge", ""),
            "ref_price": ref, "ref_source": ref_src, "off_pct": off,
            "status": status, "reasons": reasons, "history_days": hist_days,
            "first_seen": h["points"][0][0], "checked_at": now.isoformat(timespec="minutes"),
        })

    rank = {"verified": 0, "new": 1, "rejected": 2}
    results.sort(key=lambda r: (rank.get(r["status"], 3), -r["off_pct"]))
    published = [r for r in results if r["status"] in ("verified", "new")][:max_items]
    stats = {
        "seen": len(results),
        "verified": sum(1 for r in results if r["status"] == "verified"),
        "new": sum(1 for r in results if r["status"] == "new"),
        "rejected": sum(1 for r in results if r["status"] == "rejected"),
        "stores": sorted({r["store_name"] for r in results}),
    }
    feed = {"generated_at": now.isoformat(timespec="minutes"), "currency": "EGP",
            "stats": stats, "errors": errors, "deals": published, "all": results}
    save_json(HISTORY, hist)
    save_json(DEALS, feed)
    render_texts(feed)
    print(json.dumps({"stats": stats, "errors": errors,
                      "top": [{k: d[k] for k in ("store_name", "title", "price", "list_price", "off_pct", "status")}
                              for d in published[:10]]}, ensure_ascii=False, indent=1))
    return feed


# ---------------------------------------------------------------- publish texts
def render_texts(feed):
    os.makedirs(OUT, exist_ok=True)
    deals, st = feed["deals"], feed["stats"]
    day = feed["generated_at"][:10]
    lines = [f"🔥 عروض متحققة — {day}", ""]
    if not deals:
        lines.append("مفيش عرض عدّى الفلتر النهاردة. مش بننشر خصم وهمي.")
    for d in deals[:12]:
        tag = "✅ متحقق" if d["status"] == "verified" else "🆕 أول رصد"
        lp = f"{d['list_price']:,.0f}" if d["list_price"] else "—"
        lines += [f"{tag} · {d['store_name']} · خصم {d['off_pct']:.0f}%",
                  d["title"][:95],
                  f"{d['price']:,.0f} جنيه بدل {lp} جنيه",
                  d["url"], ""]
    lines += [f"اتفحص {st['seen']} عرض · اتنشر {len(deals)} · اترفض {st['rejected']}",
              "الفلتر: بنقيس كل سعر بتاريخ بنعمله بنفسنا، وأي خصم سعره مش أقل من اللي شفناه قبل كده بيتشال."]
    with open(os.path.join(OUT, "telegram.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    fb = ["أحدث العروض اللي عدّت فلتر الخصم الحقيقي 👇", ""]
    for d in deals[:20]:
        fb += [f"• {d['store_name']} — {d['title'][:80]}",
               f"  {d['price']:,.0f} جنيه (خصم {d['off_pct']:.0f}%) {d['url']}"]
    fb += ["", "بننشر بس الخصومات اللي سعرها أقل من اللي رصدناه قبل كده."]
    with open(os.path.join(OUT, "facebook.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(fb))


def report():
    feed = load_json(DEALS, {})
    if not feed:
        print("no run yet")
        return
    print("generated:", feed.get("generated_at"), feed.get("stats"))
    for d in feed.get("deals", []):
        print(f"{d['status']:9} {d['off_pct']:5.1f}%  {d['price']:>9,.0f}  {d['store_name']:10} {d['title'][:60]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--min-pct", type=float, default=15.0)
    r.add_argument("--max-items", type=int, default=40)
    sub.add_parser("report")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.min_pct, a.max_items)
    else:
        report()
