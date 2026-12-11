#!/usr/bin/env python3
"""وظائف عن بُعد — يسحب الوظائف من واجهات مجانية بدون مفتاح (RemoteOK وRemotive)،
يفلتر اللي بيقبل الشغل من أي مكان، ويكتب tools/remote-jobs.json اللي الصفحة بتقراه.
التشغيل اليومي على GitHub Actions. المصدر مكتوب في الملف ومكتوب على الصفحة.
"""
import json, re, sys, urllib.request, datetime, html

SOURCES = [
    ("RemoteOK", "https://remoteok.com/api"),
    ("Remotive", "https://remotive.com/api/remote-jobs"),
]
ANYWHERE = ["worldwide", "anywhere", "global", "work from anywhere", "any location",
            "international", "remote", "100% remote", "fully remote"]

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def fix_mojibake(text):
    """RemoteOK بيرجّع بعض العناوين بترميز مكسور (UTF-8 مقروء كـlatin-1). بنصلحه لو الشكل واضح."""
    if any(ch in text for ch in ("Ã", "ð", "ï¿½", "â")):
        try:
            text = text.encode("latin-1", "ignore").decode("utf-8", "ignore") or text
        except Exception:                             # noqa: BLE001
            pass
    return text.replace("\ufffd", "")


def clean(text, limit=260):
    if text is None:
        return ""
    text = fix_mojibake(html.unescape(TAG_RE.sub(" ", str(text))))
    text = WS_RE.sub(" ", text).strip()
    return text[:limit].rstrip() + ("…" if len(text) > limit else "")


def get(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; adawat-remote-jobs/1.0; +https://adawat-tools.github.io/adawat/)",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def ok_location(loc):
    """بنقبل بس اللي مفتوح لأي مكان. أي قيد جغرافي (US Only, Europe, UK) بيطلع بره."""
    low = (loc or "").lower().strip()
    if not low or low in ("remote", "anywhere", "worldwide", "anywhere in the world"):
        return True
    return any(a in low for a in ("worldwide", "anywhere", "global", "work from anywhere", "100% remote"))


def from_remoteok():
    out = []
    for j in get(SOURCES[0][1]):
        if not isinstance(j, dict) or not j.get("position"):
            continue                                  # العنصر الأول إشعار قانوني
        sal = ""
        lo, hi = j.get("salary_min") or 0, j.get("salary_max") or 0
        if lo and hi:
            sal = "%s–%s" % (int(lo), int(hi))
        elif lo:
            sal = "من %s" % int(lo)
        loc = j.get("location") or ""
        if not ok_location(loc):
            continue
        out.append({
            "t": clean(j.get("position"), 140),
            "co": clean(j.get("company"), 90),
            "cat": ", ".join([clean(t, 22) for t in (j.get("tags") or [])[:3]]),
            "type": "عن بُعد",
            "loc": clean(loc or "أي مكان", 60),
            "sal": sal,
            "d": clean(j.get("date"), 30),
            "u": j.get("url") or "",
            "x": clean(j.get("description"), 220),
            "s": "RemoteOK",
        })
    return out


def from_remotive():
    out = []
    for j in get(SOURCES[1][1]).get("jobs", []):
        loc = (j.get("candidate_required_location") or "").strip()
        if not ok_location(loc):
            continue
        out.append({
            "t": clean(j.get("title"), 140),
            "co": clean(j.get("company_name"), 90),
            "cat": clean(j.get("category"), 40),
            "type": clean(j.get("job_type"), 40),
            "loc": clean(loc or "أي مكان", 60),
            "sal": clean(j.get("salary"), 60),
            "d": clean(j.get("publication_date"), 30),
            "u": j.get("url") or "",
            "x": clean(j.get("description"), 220),
            "s": "Remotive",
        })
    return out


def main():
    jobs, used, failed = [], [], []
    for name, fn in (("RemoteOK", from_remoteok), ("Remotive", from_remotive)):
        try:
            got = fn()
            jobs.extend(got)
            used.append(name)
            print("%-10s %3d jobs" % (name, len(got)))
        except Exception as e:                        # noqa: BLE001
            failed.append(name)
            print("%-10s FAILED %s: %s" % (name, type(e).__name__, e), file=sys.stderr)

    seen, uniq = set(), []
    for j in sorted(jobs, key=lambda x: x["d"], reverse=True):
        key = (j["t"].lower()[:60], j["co"].lower()[:40])
        if not j["t"] or not j["u"].startswith("http") or key in seen:
            continue
        seen.add(key)
        uniq.append(j)

    if not uniq:
        print("no jobs parsed; leaving the data file untouched", file=sys.stderr)
        return 1

    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
    payload = {
        "updated": now.strftime("%Y-%m-%d %H:%M") + " (توقيت القاهرة)",
        "source": "RemoteOK (remoteok.com) + Remotive (remotive.com)",
        "stats": {"sources_ok": used, "sources_failed": failed, "kept": len(uniq[:200])},
        "jobs": uniq[:200],
    }
    with open("tools/remote-jobs.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print("wrote tools/remote-jobs.json with %d jobs" % len(payload["jobs"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
