---
name: verify-konaito-site
description: コナイトペディア（konaito.github.io、GitHub Pages の静的サイト）を、手元か本番でブラウザと HTTP で開いて確かめる手順。記事ページ（/payday/ など）、JSON-LD、FAQ、llms.txt、sitemap、IndexNow の鍵ファイルを変えたとき、PR を出す前とマージして Pages に出た後に使う。
---

# verify-konaito-site

このサイトはビルドの無い静的な HTML で、main に入ったものを GitHub Pages がそのまま出す（`.github/workflows` は無い）。手元の確認は、checkout の直下を静的に配信して読む。本番の確認は https://konaito.github.io を読む。

## Launch（手元）

checkout の直下（worktree なら worktree の直下）で、空いているポートを選んで配信する。ほかの人が使っているポートは止めない。

```sh
PORT=4180; lsof -i :$PORT        # 何も出なければ空いている。出たら別の番号にする
python3 -m http.server $PORT --bind 127.0.0.1 >/tmp/verify-konaito-site.log 2>&1 & echo $! > /tmp/verify-konaito-site.pid
```

`curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:$PORT/` が 200 を返したら使える。

## Doctor

配信しているのが今の checkout かを確かめる。手元のファイルと配信された中身が同じなら、その配信を使ってよい。

```sh
diff <(curl -s http://127.0.0.1:$PORT/payday/index.html) payday/index.html && echo 同じ
```

本番では、`curl -sI https://konaito.github.io/payday/` の `last-modified` が、マージした時刻より後かを見る。Pages の反映には数分かかる。古ければ待ってから読み直す。

## Drive

1. HTTP の確認。`check_payday.py` が記事と付帯ファイルを読み、判定を書く。

   ```sh
   OUT=~/Documents/konaito.github.io/artifacts/verify-konaito-site/$(date +%Y%m%d-%H%M%S)-local
   python3 .claude/skills/verify-konaito-site/check_payday.py --base http://127.0.0.1:$PORT --out "$OUT"
   ```

   本番は `--base https://konaito.github.io` にし、`$OUT` の末尾を `-prod` にする。

2. ブラウザの確認。agent-browser で記事を開き、見出しと FAQ の数を data 属性で数え、節ごとに撮る。全体のスクショ（`--full`）は、この記事の作りだと同じ画面が繰り返し写るので使わない。

   ```sh
   S=verify-konaito-site
   agent-browser --session $S open http://127.0.0.1:$PORT/payday/
   agent-browser --session $S set viewport 1280 900
   agent-browser --session $S eval "JSON.stringify({h1: document.querySelector('h1.firstHeading').textContent, faq: document.querySelectorAll('[data-faq-answer]').length, ld: document.querySelectorAll('script[type=\"application/ld+json\"]').length})"
   agent-browser --session $S screenshot "$OUT/top.png"
   agent-browser --session $S eval "document.getElementById('よくある質問').scrollIntoView()"
   agent-browser --session $S screenshot "$OUT/faq.png"
   ```

   スマホの幅も見るときは `set viewport 390 844` にして同じように撮る。

機能ごとの手順と、通ったと言える状態は `features/` にある。

## Evidence

証拠は本体の checkout の `artifacts/verify-konaito-site/<日時>-<local|prod>/` に置く。`artifacts/` は `.git/info/exclude` で git から外してある。worktree の中には置かない（worktree を消すと証拠も消えるため）。

- `check.json`: 各確認の名前、通ったか、詳細
- `http/*.txt`: 読んだ URL、ステータス、本文
- `*.png`: ブラウザのスクショ

判定は文言ではなく、`data-faq-answer` の属性、JSON-LD の型、ステータスで見る。

## Cleanup

自分が立てた配信だけを pid で止め、ブラウザのセッションを閉じる。証拠のディレクトリは消さない。

```sh
kill "$(cat /tmp/verify-konaito-site.pid)" && rm /tmp/verify-konaito-site.pid
agent-browser --session verify-konaito-site close
ls "$OUT"   # check.json と png が残っていること
```

## Helpers

- `check_payday.py`: 標準ライブラリだけの Python。`--base` と `--out` を取る。終了コードは、全部通れば 0、落ちた確認があれば 1、接続できなければ 2
