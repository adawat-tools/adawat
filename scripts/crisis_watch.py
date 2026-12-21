#!/usr/bin/env python3
"""مرصد الأزمات والإمداد — يجمع خلاصات RSS عامة، يصنّفها بكلمات مفتاحية، ويكتب tools/crisis-data.json.

صفر تكلفة: مفيش مفاتيح API. التشغيل اليومي على GitHub Actions.
لو خلاصة فشلت، باقي الخلاصات تكمل، والملف القديم ما يتمسحش لو مفيش ولا خبر جديد.
"""
import json, re, sys, urllib.request, datetime, html

FEEDS = [
    ("BBC عربي",        "https://feeds.bbci.co.uk/arabic/rss.xml", "ar"),
    ("الجزيرة",         "https://www.aljazeera.net/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "ar"),
    ("BBC Business",    "https://feeds.bbci.co.uk/news/business/rss.xml", "en"),
    ("CNBC Markets",    "https://www.cnbc.com/id/100003114/device/rss/rss.html", "en"),
    ("WSJ Markets",     "https://feeds.a.dj.com/rss/RSSMarketsMain.xml", "en"),
    ("BBC World",       "https://feeds.bbci.co.uk/news/world/rss.xml", "en"),
]

KEYWORDS = {
    "prices": ["سعر", "أسعار", "اسعار", "غلاء", "تضخم", "سلعة", "سلع", "قمح", "زيت", "سكر", "أرز", "لحوم", "دقيق",
               "price", "prices", "inflation", "cost", "food", "wheat", "oil price", "commodit"],
    "supply": ["شحن", "إمداد", "امداد", "سلاسل", "ميناء", "موانئ", "حاويات", "استيراد", "تصدير", "نقل", "بضائع", "شحنة",
               "shipping", "supply chain", "port", "container", "freight", "import", "export", "logistic"],
    "money":  ["دولار", "عملة", "عملات", "جنيه", "يورو", "صرف", "ذهب", "فائدة", "بنك", "مركزي", "اقتصاد", "نفط", "بترول",
               "currency", "dollar", "euro", "gold", "interest rate", "central bank", "economy", "oil", "market"],
    "boycott":["مقاطعة", "مقاطعه", "بديل", "بدائل", "حملة", "علامة تجارية", "boycott", "alternative", "brand"],
}
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def clean(text, limit=200):
    if not text:
        return ""
    text = text.replace("<![CDATA[", " ").replace("]]>", " ")
    text = TAG_RE.sub(" ", html.unescape(text))
    text = WS_RE.sub(" ", text).strip()
    return text[:limit].rstrip() + ("…" if len(text) > limit else "")


def classify(title, desc):
    """كلمة في العنوان بتوزن 2، وكلمة في الوصف 1. لازم نتيجة 2 على الأقل، وإلا الخبر مالوش علاقة."""
    t, d = title.lower(), (desc or "").lower()

    def hits(text, words):
        """حدود كلمة حقيقية: «سكر» ما تتحسبش جوه «عسكري»، و«أسعار» تتحسب جوه «الأسعار»."""
        n = 0
        for w in words:
            if re.search(r"[a-z]", w):
                pat = r"\b" + re.escape(w) + r"\b"
            else:
                pat = r"(?<![\u0600-\u06FF])(?:وبال|بال|كال|فال|وال|ال|و|ب|ل|ك|ف)?" + re.escape(w) + r"(?![\u0600-\u06FF])"
            if re.search(pat, text):
                n += 1
        return n

    best, best_score = None, 0
    for cat, words in KEYWORDS.items():
        th = hits(t, words)
        if th == 0:            # لازم الكلمة تبقى في العنوان نفسه، الوصف لوحده مش كفاية
            continue
        score = 3 * th + hits(d, words)
        if score > best_score:
            best, best_score = cat, score
    return best


def parse_date(raw):
    raw = (raw or "").strip()
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z",
                "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            return dt
        except ValueError:
            continue
    return None


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36 adawat-crisis-watch/1.0",
        "Accept": "application/rss+xml, application/xml, text/xml, */*",
    })
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def items_from(xml_text, source_name):
    out = []
    for block in re.findall(r"<item[\s>].*?</item>", xml_text, re.S) + re.findall(r"<entry[\s>].*?</entry>", xml_text, re.S):
        def pick(tag):
            m = re.search(r"<%s[^>]*>(.*?)</%s>" % (tag, tag), block, re.S)
            return m.group(1) if m else ""
        title = clean(pick("title"), 180)
        link = clean(pick("link"), 300)
        if not link:
            m = re.search(r'<link[^>]*href="([^"]+)"', block)
            link = m.group(1) if m else ""
        desc = clean(pick("description") or pick("summary") or pick("content"), 220)
        dt = parse_date(pick("pubDate") or pick("published") or pick("updated") or pick("dc:date"))
        cat = classify(title, desc)
        if not title or not link.startswith("http") or cat is None:
            continue
        out.append({
            "t": title, "u": link, "s": source_name, "x": desc,
            "d": (dt or datetime.datetime.now(datetime.timezone.utc)).isoformat(timespec="seconds"),
            "c": cat,
        })
    return out


def main():
    all_items, ok, failed = [], 0, []
    for name, url, _lang in FEEDS:
        try:
            got = items_from(fetch(url), name)
            all_items.extend(got)
            ok += 1
            print("%-16s %3d items" % (name, len(got)))
        except Exception as e:                      # noqa: BLE001
            failed.append(name)
            print("%-16s FAILED %s: %s" % (name, type(e).__name__, e), file=sys.stderr)

    seen, uniq = set(), []
    for it in sorted(all_items, key=lambda i: i["d"], reverse=True):
        key = re.sub(r"[^\w\u0600-\u06FF]+", "", it["t"].lower())[:90]
        if key in seen:
            continue
        seen.add(key)
        uniq.append(it)

    if not uniq:
        print("no items parsed; leaving the data file untouched", file=sys.stderr)
        return 1

    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
    payload = {
        "updated": now.strftime("%Y-%m-%d %H:%M") + " (توقيت القاهرة)",
        "sources": "، ".join(n for n, _u, _l in FEEDS if n not in failed),
        "stats": {"feeds_ok": ok, "feeds_failed": failed, "items": len(uniq[:160])},
        "items": uniq[:160],
    }
    with open("tools/crisis-data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print("wrote tools/crisis-data.json with %d items" % len(payload["items"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
