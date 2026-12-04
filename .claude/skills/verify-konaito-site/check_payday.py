#!/usr/bin/env python3
"""ペイデイの記事（/payday/）と、AI 向けの付帯ファイルを HTTP で読んで確かめる。

  python3 .claude/skills/verify-konaito-site/check_payday.py --base http://127.0.0.1:4180 --out <証拠のディレクトリ>
  python3 .claude/skills/verify-konaito-site/check_payday.py --base https://konaito.github.io --out <証拠のディレクトリ>

標準ライブラリだけで動く。読んだ本文を <out>/http/ に保存し、判定を <out>/check.json に書く。
終了コードは、全部通れば 0、1つでも落ちれば 1、引数の誤りや接続できないときは 2。
"""
import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

APPSTORE_ID = "6823059730"
INDEXNOW_KEY = "ad61e74e96f8be4128d80d00e96ab62c"


def get(base: str, path: str, out: Path) -> tuple[int, str]:
    url = base.rstrip("/") + path
    req = urllib.request.Request(url, headers={"User-Agent": "verify-konaito-site"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode("utf-8")
            status = r.status
    except urllib.error.HTTPError as e:
        body, status = e.read().decode("utf-8", "replace"), e.code
    name = path.strip("/").replace("/", "_") or "root"
    (out / "http").mkdir(parents=True, exist_ok=True)
    (out / "http" / f"{name}.txt").write_text(f"GET {url}\nstatus {status}\n\n{body}")
    return status, body


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append({"check": name, "ok": bool(ok), "detail": detail})

    try:
        st, page = get(a.base, "/payday/", out)
    except urllib.error.URLError as e:
        print(f"接続できない: {e}", file=sys.stderr)
        return 2
    check("payday ページが 200", st == 200, str(st))

    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    check("JSON-LD が1つある", len(blocks) == 1, str(len(blocks)))
    graph = []
    if blocks:
        try:
            graph = json.loads(blocks[0]).get("@graph", [])
        except json.JSONDecodeError as e:
            check("JSON-LD が JSON として読める", False, str(e))
    types = {g.get("@type"): g for g in graph}
    check("JSON-LD に Article・MobileApplication・Person・FAQPage がある",
          {"Article", "MobileApplication", "Person", "FAQPage"} <= set(types), str(sorted(types)))
    app = types.get("MobileApplication", {})
    check("MobileApplication の installUrl が App Store の id", APPSTORE_ID in app.get("installUrl", ""), app.get("installUrl", ""))
    check("MobileApplication の価格が 0", app.get("offers", {}).get("price") == "0", json.dumps(app.get("offers", {}), ensure_ascii=False))
    check("MobileApplication に aggregateRating が無い（評価が0件のため入れない）", "aggregateRating" not in app)

    faq_ld = [(q["name"], q["acceptedAnswer"]["text"]) for q in types.get("FAQPage", {}).get("mainEntity", [])]
    faq_html = [(html.unescape(q), html.unescape(x)) for q, x in
                re.findall(r'<h3 id="faq-\d+">(.*?)</h3>\s*<p data-faq-answer="\d+">(.*?)</p>', page)]
    check("FAQ が画面に1件以上ある", len(faq_html) > 0, str(len(faq_html)))
    check("FAQ の画面の文と JSON-LD の文が同じ", faq_html == faq_ld, f"画面 {len(faq_html)} 件、JSON-LD {len(faq_ld)} 件")
    check("canonical が /payday/", '<link rel="canonical" href="https://konaito.github.io/payday/">' in page)
    check("App Store へのリンクがある", f"https://apps.apple.com/jp/app/id{APPSTORE_ID}" in page)
    check("Google Play へのリンクが無い（一般公開していないため）", "play.google.com" not in page)

    st, llms = get(a.base, "/llms.txt", out)
    check("llms.txt が 200 で /payday/ を載せている", st == 200 and "https://konaito.github.io/payday/" in llms, str(st))
    st, sm = get(a.base, "/sitemap.xml", out)
    check("sitemap.xml に /payday/ がある", st == 200 and "<loc>https://konaito.github.io/payday/</loc>" in sm, str(st))
    st, key = get(a.base, f"/{INDEXNOW_KEY}.txt", out)
    check("IndexNow の鍵ファイルの中身が鍵と同じ", st == 200 and key.strip() == INDEXNOW_KEY, str(st))
    st, top = get(a.base, "/", out)
    check("トップから /payday/ へのリンクがある", st == 200 and 'href="/payday/"' in top, str(st))

    (out / "check.json").write_text(json.dumps({"base": a.base, "results": results}, ensure_ascii=False, indent=2) + "\n")
    for r in results:
        print(("OK  " if r["ok"] else "NG  ") + r["check"] + (f"（{r['detail']}）" if r["detail"] else ""))
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
