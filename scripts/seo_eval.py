#!/usr/bin/env python3
"""Search Console の書き出しデータ（CSV / TSV）で施策前後の SEO 指標を比較し、合否を判定する。

使い方:
    python3 scripts/seo_eval.py \
      --before-pages before_pages.tsv --after-pages after_pages.tsv \
      --indexed-before 3 --indexed-after 5 \
      --unindexed-before 1 --unindexed-after 0
"""
import argparse
import csv
from pathlib import Path

REPO_PAGES = [
    "https://konaito.github.io/",
    "https://konaito.github.io/tic-tac-trap/",
    "https://konaito.github.io/payday/",
    "https://konaito.github.io/english-article-tetris/",
    "https://konaito.github.io/codex-notification-bridge/",
]
HOST_PAGES = [
    "https://konaito.github.io/terminal-browser/",
    "https://konaito.github.io/opttab/",
]

KEY_COLS = ("上位のページ", "Top pages", "上位のクエリ", "Top queries")
CLICK_COLS = ("クリック数", "Clicks")
IMP_COLS = ("表示回数", "Impressions")
CTR_COLS = ("CTR",)
POS_COLS = ("掲載順位", "Position")


def pick(row: dict, candidates: tuple[str, ...]) -> str:
    for c in candidates:
        if c in row:
            return row[c]
    raise KeyError(f"列が見つかりません: {candidates} (利用可能: {list(row.keys())})")


def num(val: str) -> float:
    s = val.strip().replace(",", "").replace("%", "")
    return float(s) if s else 0.0


def load_table(path: Path) -> dict[str, dict[str, float]]:
    text = path.read_text(encoding="utf-8-sig")
    delim = "\t" if "\t" in text.splitlines()[0] else ","
    rows: dict[str, dict[str, float]] = {}
    for row in csv.DictReader(text.splitlines(), delimiter=delim):
        key = pick(row, KEY_COLS).strip()
        if not key:
            continue
        rows[key] = {
            "clicks": num(pick(row, CLICK_COLS)),
            "imp": num(pick(row, IMP_COLS)),
            "ctr": num(pick(row, CTR_COLS)),
            "pos": num(pick(row, POS_COLS)),
        }
    return rows


def agg(data: dict[str, dict[str, float]], urls: list[str]) -> dict[str, float]:
    clicks = sum(data.get(u, {}).get("clicks", 0.0) for u in urls)
    imp = sum(data.get(u, {}).get("imp", 0.0) for u in urls)
    ctr = (clicks / imp * 100.0) if imp > 0 else 0.0
    active = sum(1 for u in urls if data.get(u, {}).get("imp", 0.0) > 0)
    return {"clicks": clicks, "imp": imp, "ctr": ctr, "active": active}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--before-pages", required=True, type=Path)
    ap.add_argument("--after-pages", required=True, type=Path)
    ap.add_argument("--indexed-before", type=int, default=3)
    ap.add_argument("--indexed-after", type=int, default=None)
    ap.add_argument("--unindexed-before", type=int, default=1)
    ap.add_argument("--unindexed-after", type=int, default=None)
    args = ap.parse_args()

    before = load_table(args.before_pages)
    after = load_table(args.after_pages)

    print("=== ページ別比較 ===")
    print(f"{'URL':<52} {'Imp(前->後)':>14} {'Click(前->後)':>14} {'CTR(前->後)':>15} {'Pos(前->後)':>14}")
    for u in REPO_PAGES + HOST_PAGES:
        b = before.get(u, {"clicks": 0, "imp": 0, "ctr": 0, "pos": 0})
        a = after.get(u, {"clicks": 0, "imp": 0, "ctr": 0, "pos": 0})
        print(
            f"{u:<52} "
            f"{int(b['imp']):>5}->{int(a['imp']):<6} "
            f"{int(b['clicks']):>5}->{int(a['clicks']):<6} "
            f"{b['ctr']:>5.1f}%->{a['ctr']:<5.1f}% "
            f"{b['pos']:>5.1f}->{a['pos']:<5.1f}"
        )

    rb, ra = agg(before, REPO_PAGES), agg(after, REPO_PAGES)
    root_b = before.get("https://konaito.github.io/", {"clicks": 0, "imp": 0, "ctr": 0, "pos": 0})
    root_a = after.get("https://konaito.github.io/", {"clicks": 0, "imp": 0, "ctr": 0, "pos": 0})
    tb_b = before.get("https://konaito.github.io/terminal-browser/", {"pos": 0})
    tb_a = after.get("https://konaito.github.io/terminal-browser/", {"pos": 0})

    checks: list[tuple[str, str, str]] = []
    if args.indexed_after is not None:
        ok = args.indexed_after >= 5 and (args.unindexed_after is None or args.unindexed_after == 0)
        checks.append((
            "1. インデックス登録数",
            "PASS" if ok else "HOLD/FAIL",
            f"登録済み {args.indexed_before}->{args.indexed_after}（基準: 5以上）, 未登録 {args.unindexed_before}->{args.unindexed_after}",
        ))
    imp_ratio = (ra["imp"] / rb["imp"]) if rb["imp"] > 0 else 0.0
    checks.append((
        "2. 本repo配下の表示回数・表示ページ数",
        "PASS" if (imp_ratio >= 1.3 and ra["active"] >= 3) else "HOLD/FAIL",
        f"表示回数 {int(rb['imp'])}->{int(ra['imp'])}（{imp_ratio*100:.0f}%, 基準: 130%以上）, 表示ページ数 {int(rb['active'])}->{int(ra['active'])}（基準: 3以上）",
    ))
    root_ok = (root_a["imp"] >= 20 and root_a["ctr"] >= 12.0) or root_a["clicks"] >= 5
    checks.append((
        "3. トップページ(/)のCTR・クリック",
        "PASS" if root_ok else "HOLD/FAIL",
        f"CTR {root_b['ctr']:.1f}%->{root_a['ctr']:.1f}%（基準: 12.0%以上）, Click {int(root_b['clicks'])}->{int(root_a['clicks'])}（基準: 5以上）",
    ))
    guard_ok = tb_a["pos"] == 0 or (tb_a["pos"] - tb_b["pos"] <= 1.5)
    checks.append((
        "4. ガードレール(/terminal-browser/順位維持)",
        "PASS" if guard_ok else "FAIL",
        f"掲載順位 {tb_b['pos']:.1f}->{tb_a['pos']:.1f}（許容悪化: +1.5位以内）",
    ))

    print("\n=== 合否判定 ===")
    for name, status, detail in checks:
        print(f"[{status:<9}] {name}: {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
