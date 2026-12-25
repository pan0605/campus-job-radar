# -*- coding: utf-8 -*-
"""校招宝开放 API 抓取器：限流、429 退避、署名与原样链接保留。仅标准库。"""
import argparse
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://xiaozhaobao.com.cn/api/open/v1/jobs"
HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://xiaozhaobao.com.cn/"}
ATTRIBUTION = "数据来源：校招宝（https://xiaozhaobao.com.cn）"


def get(url, gap=2.2, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8")), None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                ra = e.headers.get("Retry-After")
                try:
                    ra = float(ra) if ra else 3.0
                except ValueError:
                    ra = 3.0
                try:
                    body = json.loads(e.read().decode("utf-8"))
                    ra = max(ra, float(body.get("retry_after_seconds", 3)))
                except Exception:
                    pass
                wait = max(gap, ra + 0.4)
                sys.stderr.write(f"429 backoff {wait:.1f}s (try {i+1}/{tries})\n")
                time.sleep(wait)
                continue
            if e.code == 403:
                return None, "403"
            sys.stderr.write(f"HTTP {e.code} {url}\n")
            return None, str(e.code)
        except Exception as e:
            sys.stderr.write(f"ERR {e} {url}\n")
            time.sleep(gap)
    return None, "retry-exhausted"


def build_keywords(profile, override=None):
    if override:
        return [x.strip() for x in override.split(",") if x.strip()]
    kws = list(profile.get("keywords") or [])
    for x in (profile.get("directions") or []) + (profile.get("skills") or []):
        if x and x not in kws:
            kws.append(x)
    return kws[:16]


def main():
    ap = argparse.ArgumentParser(description="校招宝开放 API 抓取（≥2s 间隔 + 429 退避）")
    ap.add_argument("--profile", help="profile.json")
    ap.add_argument("--keywords", help="逗号分隔关键词，覆盖 profile 自动派生")
    ap.add_argument("--intern", default="1", help="1=实习, 0=不限")
    ap.add_argument("--batch", default="", help="校招批次，如 秋招/春招/提前批")
    ap.add_argument("--max-pages", type=int, default=6)
    ap.add_argument("--gap", type=float, default=2.2)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    profile = {}
    if a.profile:
        with open(a.profile, encoding="utf-8") as f:
            profile = json.load(f)
    kws = build_keywords(profile, a.keywords)
    if not kws:
        print("ERROR: 无关键词，请先勾选标签或传 --keywords", file=sys.stderr)
        return 2
    items, seen, meta = [], set(), {}
    for kw in kws:
        page, cnt = 1, 0
        while page <= a.max_pages:
            params = {"q": kw, "page": page, "size": 50}
            if a.intern == "1":
                params["intern"] = "1"
            if a.batch:
                params["batch"] = a.batch
            url = BASE + "?" + urllib.parse.urlencode(params)
            data, err = get(url, a.gap)
            time.sleep(a.gap)
            if not data or "results" not in data:
                meta[kw] = f"FAILED({err}) page {page}"
                break
            batch = data.get("results") or []
            for it in batch:
                jid = it.get("id")
                if jid and jid in seen:
                    continue
                if jid:
                    seen.add(jid)
                it["_kw"] = kw
                it["_attribution"] = ATTRIBUTION
                items.append(it)
                cnt += 1
            if page == 1:
                _m = data.get("_meta") or {}
                meta[kw] = f"total={_m.get('total')} pages={_m.get('pages')}"
            if not (data.get("_meta") or {}).get("has_more") or not batch:
                break
            page += 1
        sys.stderr.write(f"[{kw}] {cnt} items\n")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"items": items, "meta": meta, "count": len(items),
                   "attribution": ATTRIBUTION,
                   "fetched_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")},
                  f, ensure_ascii=False, indent=1)
    print(f"FETCHED {len(items)} items from {len(kws)} keywords -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
