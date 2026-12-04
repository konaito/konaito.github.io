# トップから記事への導線

トップ（/）から、各記事へ行けること。検索エンジンが記事を見つける道にもなる。

## Sub-features

- サイドの「このサイト」の一覧（奪い三目、ペイデイ、English Article Tetris など）
- 「主な公開作品」の表の名称のリンク

## How to get to it (user POV)

https://konaito.github.io/ を開き、左のサイドか、本文の「主な公開作品」の表から記事の名前を押す。

## Driving it with agent-browser

```sh
agent-browser --session verify-konaito-site open http://127.0.0.1:$PORT/
agent-browser --session verify-konaito-site eval "[...document.querySelectorAll('a[href=\"/payday/\"]')].length"
```

2以上なら、サイドと表の両方にリンクがある。押して /payday/ の h1 が「ペイデイ（給料日アプリ）」になることも見る。

## Gotchas

- トップの表の中身は data.json から作る部分と手書きの部分がある。作品の表は手書きの HTML
