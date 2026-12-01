#!/usr/bin/env python3
"""記事ページの脚注、リンク、JSON-LD、sitemap の整合を確かめる。

    python3 scripts/check_refs.py

脚注の一覧（class="references"）を持つ HTML を記事ページとして扱う。
外れが1つでもあれば内容を表示し、終了コード 1 で終わる。
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://konaito.github.io"


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []          # 出てきた順の id
        self.hrefs = []        # a の href
        self.cites = []        # 脚注の一覧にある id（並び順）
        self.refs = []         # 本文の参照 (id, 表示している番号)
        self.jsonld = []
        self.canonical = None
        self._in_refs = 0
        self._sup = False
        self._ref_target = None
        self._jsonld = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        classes = (a.get("class") or "").split()
        if tag == "ol" and "references" in classes:
            self._in_refs = 1
        elif tag == "ol" and self._in_refs:
            self._in_refs += 1
        if tag == "li" and self._in_refs == 1 and "id" in a:
            self.cites.append(a["id"])
        if tag == "sup" and "reference" in classes:
            self._sup = True
        if tag == "a" and "href" in a:
            self.hrefs.append(a["href"])
            if self._sup:
                self._ref_target = a["href"]
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "script" and a.get("type") == "application/ld+json":
            self._jsonld = ""

    def handle_endtag(self, tag):
        if tag == "ol" and self._in_refs:
            self._in_refs -= 1
        if tag == "sup":
            self._sup = False
            self._ref_target = None
        if tag == "script" and self._jsonld is not None:
            self.jsonld.append(self._jsonld)
            self._jsonld = None

    def handle_data(self, data):
        if self._jsonld is not None:
            self._jsonld += data
        elif self._sup and self._ref_target:
            m = re.fullmatch(r"\[(\d+)\]", data.strip())
            if m:
                self.refs.append((self._ref_target.lstrip("#"), int(m.group(1))))


def local_target(href):
    """サイト内の絶対パスを、リポジトリ内のファイルに直す。"""
    path = href.split("#")[0].split("?")[0]
    target = ROOT / path.lstrip("/")
    return target / "index.html" if path.endswith("/") else target


def check_page(path, errors):
    page = Page()
    page.feed(path.read_text(encoding="utf-8"))
    rel = path.relative_to(ROOT)

    for i in sorted({i for i in page.ids if page.ids.count(i) > 1}):
        errors.append(f"{rel}: id が重複している: {i}")
    for cite, number in page.refs:
        if cite not in page.cites:
            errors.append(f"{rel}: 本文の [{number}] が指す #{cite} が脚注に無い")
        elif page.cites.index(cite) + 1 != number:
            errors.append(f"{rel}: #{cite} は脚注の{page.cites.index(cite) + 1}番目だが、本文は [{number}]")
    used = {cite for cite, _ in page.refs}
    for cite in page.cites:
        if cite not in used:
            errors.append(f"{rel}: 脚注 #{cite} が本文から参照されていない")
    for href in page.hrefs:
        if href.startswith("#") and href[1:] not in page.ids:
            errors.append(f"{rel}: ページ内リンク {href} の先が無い")
        elif href.startswith("/") and not href.startswith("//") and not local_target(href).exists():
            errors.append(f"{rel}: サイト内リンク {href} の先がリポジトリに無い")
    for block in page.jsonld:
        try:
            json.loads(block)
        except json.JSONDecodeError as e:
            errors.append(f"{rel}: JSON-LD が JSON として読めない: {e}")
    return page


def main():
    errors = []
    pages = {}
    for path in sorted(ROOT.glob("**/*.html")):
        if "node_modules" in path.parts:
            continue
        if 'class="references' in path.read_text(encoding="utf-8"):
            pages[path] = check_page(path, errors)
    if not pages:
        errors.append("記事ページが1つも見つからない")

    locs = [e.text for e in ET.parse(ROOT / "sitemap.xml").getroot().iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    for path, page in pages.items():
        rel = path.relative_to(ROOT)
        if not page.canonical:
            errors.append(f"{rel}: canonical が無い")
        elif page.canonical not in locs:
            errors.append(f"{rel}: canonical {page.canonical} が sitemap.xml に無い")

    for path, page in pages.items():
        print(f"{path.relative_to(ROOT)}: 脚注 {len(page.cites)} 件、本文の参照 {len(page.refs)} か所")
    print(f"sitemap.xml: {len(locs)} 件")
    if errors:
        print("\n".join(["", "外れ:"] + [f"- {e}" for e in errors]))
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
