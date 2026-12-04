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

IndexNow へ送ったかは、送ったときの HTTP ステータス（200 か 202）で見る。鍵ファイルが本番で 200 を返してから、中身を変えた URL だけを送る。

```sh
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://api.indexnow.org/indexnow \
  -H 'Content-Type: application/json; charset=utf-8' \
  -d '{"host":"konaito.github.io","key":"ad61e74e96f8be4128d80d00e96ab62c","keyLocation":"https://konaito.github.io/ad61e74e96f8be4128d80d00e96ab62c.txt","urlList":["https://konaito.github.io/payday/"]}'
```

## Gotchas

- 記事を足したら、llms.txt と sitemap.xml の両方に足す。sitemap の lastmod は、中身を変えた日にする
- IndexNow は中身が変わった URL だけを送る。届く先は Bing などで、Google には届かない
- このサイトは Cloudflare のゾーンではないので、Search for Agents（`/.well-known/search`）は使えない
