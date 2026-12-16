# 検索対策（SEO）

2026-11-17。`uniiqcode/claude-skills` の `seo-uniiqcode` スキルの手順に沿って入れた。正式な URL は **https://uniiqcode.com/yado-kuchikomi/**。

| スキルの手順 | 中身 | 場所 |
|---|---|---|
| 1. 正式な URL | `https://uniiqcode.com/yado-kuchikomi/`（canonical・OGP・サイトマップ・構造化データ） | `site/template.html`、`scripts/build_site.py` の `SITE_URL` |
| 2. 中身を HTML に | 宿の一覧（名前・場所・良いところ・注意点・行き方）をビルドの時に HTML に書き込む。絞り込みは JavaScript で出し入れ | `scripts/build_site.py` の `card()` |
| 3. 基本の META | title「宿の口コミ｜クチコミを読んで見つけた田舎の宿・遍路宿」、description（約90文字）、canonical、`lang="ja"`、h1、アイコンの alt・大きさ | `site/template.html` |
| 4. 共有した時の表示 | OGP と X のカード。絵は柿色の中央にアイコン（1200×630、`og.jpg`） | `site/template.html`、`scripts/make_icons.py` |
| 5. サイトマップ | `sitemap.xml`（日付は作った日）。ページを毎日 0:05 に作り直す | `scripts/build_site.py`、`.github/workflows/pages.yml` |
| 6. 構造化データ | `WebSite` と `ItemList`（宿の名前とページの中の `#id`）。宿の評価（★）は自分の評価ではないので `AggregateRating` は使わない | `scripts/build_site.py` の `json_ld` |
| 7. 速さ | 大きな絵は無い。フォントは読み込まない（端末の明朝・ゴシック） | — |

## 公開後に人がすること（スキルの手順8）

1. Google Search Console（`uniiqcode.com` のドメインプロパティは登録済み）で `https://uniiqcode.com/yado-kuchikomi/sitemap.xml` を送信する
2. 「URL 検査」で `https://uniiqcode.com/yado-kuchikomi/` の登録をリクエストする
3. `uniiqcode/uniiqcode.github.io` の `robots.txt` に `Sitemap: https://uniiqcode.com/yado-kuchikomi/sitemap.xml` を1行足す（トップの一覧に足すかは人が決める）

2026-11-18: 1〜3 は済み（サイトマップは「成功しました」・6ページ、トップの登録をリクエスト、robots.txt は uniiqcode.github.io #37）。県のページを足すとサイトマップに自動で入る

## 2026-12-16 強化: 宿ごとのページ・パンくず・サイトマップの日付

人が「宿の口コミのサイトの SEO を強化したい」（その後に英語版を1つの県で試す）。

- **宿ごとのページ**: 宿の名前で探す人（例「黒川温泉 旅館 山河 口コミ」）に届くように、宿1軒に1ページ。それまで宿は県のページの中の `#h<番号>` だけだった
  - クチコミのまとめ（`review`）がある候補の宿 → `<県>/h<hotelNo>/`。まとめの無い宿は中身が薄いので作らない
  - 同じ宿が2つの県・特集にある時（例: 大城＝山口と瀬戸内海の島）は、まとめのある方の、先に調べたページに1つだけ
  - 紹介した宿（`data/yado.json`）は、同じ宿の候補のページがあればそこに「紹介した時のまとめ」を出す（写真とまとめは1回だけ）。無ければ `yado/<id>/`（遍路宿・初めのころの宿）
  - title「<宿の名前>のクチコミまとめ｜<県>・<場所>｜宿の口コミ」、description は宿の一言＋読んだクチコミの件数
  - 県のページ・トップ・遍路宿のページの各宿から「この宿のページ →」。宿のページから県の候補の一覧（`../#h<番号>`）と、同じ県のほかの候補へ
  - PR の表記・楽天トラベルの写真のクレジットは、県のページと同じ
- **パンくず**: 画面（`.crumb`）と構造化データ `BreadcrumbList`（トップ → 県 → 宿）。県のページの `ItemList` の URL は宿のページ
- **サイトマップの日付**: 毎日の作り直しの日ではなく、データに書いてある日付（調べた日・クチコミを読んだ日・紹介した日）のうち今日までで一番新しい日。毎日すべてが「今日」だと Google が日付を信用しなくなるため
- 段のページ（`s1/`〜`s4/`）は今までどおり `noindex` でサイトマップに入れない。投稿に貼る URL も今までどおり
- テスト: `tests/test_site.py` の `TestInnPages`

### 公開後に人がすること

1. Search Console の「サイトマップ」で、検出されたページが増えたか見る（11 → 約100）
2. 1〜2週間後、「ページ」で宿のページが登録され始めたか見る。「検出 - インデックス未登録」が多ければ Claude に相談
