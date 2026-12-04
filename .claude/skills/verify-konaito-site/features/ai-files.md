# AI 向けの付帯ファイル

AI と検索エンジンがサイトの中身を見つけるためのファイル。

## Sub-features

- `/llms.txt`: サイトの説明と、記事の一覧（ペイデイ、奪い三目、内藤剛汰）
- `/sitemap.xml`: 記事の URL と lastmod
- `/robots.txt`: 全部を許可し、sitemap を指す
- `/ad61e74e96f8be4128d80d00e96ab62c.txt`: IndexNow の鍵ファイル。中身は鍵そのもの

## How to get to it (user POV)

人は直接は開かない。AI のクローラーと検索エンジンが読む。確かめるときは URL を直接読む。

## Driving it with check_payday.py と curl

`check_payday.py` が llms.txt、sitemap.xml、鍵ファイルを読み、/payday/ が載っているか、鍵の中身が合っているかを見る。

IndexNow へ送ったかは、送ったときの HTTP ステータス（200 か 202）で見る。送り方は payday-ring の repo の `seo/README.md` にある。

## Gotchas

- 記事を足したら、llms.txt と sitemap.xml の両方に足す。sitemap の lastmod は、中身を変えた日にする
- IndexNow は中身が変わった URL だけを送る。届く先は Bing などで、Google には届かない
- このサイトは Cloudflare のゾーンではないので、Search for Agents（`/.well-known/search`）は使えない
