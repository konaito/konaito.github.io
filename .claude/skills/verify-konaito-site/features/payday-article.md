# ペイデイの記事（/payday/）

iPhoneアプリ「ペイデイ - 給料日カウントダウン」（App Store の id6823059730）の記事。人と AI の両方に、アプリが何をするか、価格、対応端末、よくある質問を伝える。

## Sub-features

- 冒頭の説明と情報の表（価格、対応環境、公開日、最新版）
- 機能、計算のしくみ、プライバシーの節
- 似たアプリの表（App Store の説明文から読める範囲だけを書く）
- よくある質問。画面の文と JSON-LD の FAQPage の文が同じであること
- JSON-LD（Article、MobileApplication、Person、FAQPage）

## How to get to it (user POV)

トップのサイドの「このサイト」か、「主な公開作品」の表の「ペイデイ」を押す。直接は https://konaito.github.io/payday/ 。

## Driving it with agent-browser と check_payday.py

1. `check_payday.py --base <手元か本番>` を流す。JSON-LD と FAQ の一致、canonical、App Store のリンク、Google Play のリンクが無いことを見る
2. agent-browser で開き、`document.querySelectorAll('[data-faq-answer]').length` が JSON-LD の FAQ の件数と同じかを見る
3. `#似たアプリ` と `#よくある質問` まで送って撮る

通ったと言えるのは、`check.json` の全部が ok で、スクショに表と FAQ が崩れずに出ているとき。

## Gotchas

- FAQ を直すときは、画面の `<p data-faq-answer>` と JSON-LD の `acceptedAnswer.text` の両方を同じ文にする。片方だけ直すと check_payday.py が落ちる
- App Store の評価は 2026-12-04 の時点で0件なので、JSON-LD に `aggregateRating` を入れない
- Android 版は Google Play で一般公開していない（2026-12-04）。Google Play へのリンクを張らない
- 似たアプリの表は、各アプリの App Store の説明文に書いてあることだけを書く。説明文に無い機能を「無い」と書かない
- 全体のスクショ（`--full`）は同じ画面が繰り返し写る。節ごとに scrollIntoView して撮る
