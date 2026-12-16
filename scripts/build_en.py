"""英語版のページ（/en/）を作る。build_site.py の build() から呼ぶ。

- 2026-12-16 人の決定: まず1つの県（特集「瀬戸内海の島」）で試す。宿のリンクは無しで始め、反応を見てから Agoda などに登録する
- 中身は訳すのではなく、外国の人向けに書き直したもの（data/en/<slug>.json。文は AI、事実は人が確かめる）
- 数字（評価・件数・夕食の点・日付・軒数）は日本語版のデータ（data/prefs/<slug>.json）から取る。英語のファイルには書かない
- 楽天トラベルの写真は載せない（写真のそばにテキストリンクが要るが、英語版はリンクを付けないため）
- 日本語版の同じページと hreflang で結ぶ
"""
import datetime
import glob
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
e = html.escape
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def load_en():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "en", "*.json"))):
        with open(path, encoding="utf-8") as f:
            out.append(json.load(f))
    return out


def en_date(s):
    d = datetime.date.fromisoformat(s)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def display_name(t, c):
    """英語の名前。読み方が確かでない宿は name を空にして、label（説明）と日本語の名前で出す"""
    return t["name"] or t["label"]


def json_ld(site_url, crumbs):
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "name": "Yado Kuchikomi", "url": site_url + "en/", "inLanguage": "en"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]},
    ]}
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def layout(*, site_url, title, desc, url, ja_url, depth, body, crumbs):
    up = "../" * depth
    alt = (f'<link rel="alternate" hreflang="en" href="{url}">\n'
           + (f'<link rel="alternate" hreflang="ja" href="{ja_url}">\n'
              f'<link rel="alternate" hreflang="x-default" href="{ja_url}">\n' if ja_url else ""))
    ja_link = f'<a href="{ja_url}" hreflang="ja" lang="ja">日本語</a>' if ja_url else ""
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
{alt}<meta name="theme-color" content="#D8691A">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Yado Kuchikomi">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{site_url}assets/og.jpg">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}assets/favicon.ico" sizes="any">
<link rel="icon" href="{up}assets/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{up}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{up}assets/style.css">
<script type="application/ld+json">{json_ld(site_url, crumbs)}</script>
</head>
<body>
<header class="top">
  <div class="wrap">
    <a href="{up}en/" style="display:contents;color:inherit;text-decoration:none"><img src="{up}assets/icon-192.png" width="64" height="64" alt="Yado Kuchikomi logo"></a>
    <div>
      <p class="site" style="margin:0;font-size:26px;font-weight:700;letter-spacing:.02em;line-height:1.2">Yado Kuchikomi</p>
      <p class="tag">Japanese inn reviews, read for you</p>
    </div>
  </div>
</header>
<div class="wrap"><nav class="tabs" aria-label="Pages"><a href="{up}en/">Home</a>{ja_link}</nav></div>
{body}
<footer>
  <div class="wrap">
    <p>Summaries are our own words for what three or more guest reviews say (counts and ratings as of the date shown). We do not copy reviews. Ratings are from Rakuten Travel (a Japanese booking site) or Google Maps, as shown for each inn. Prices and availability are not shown: check with the inn or your booking site.</p>
    <p>The English pages have no advertising or affiliate links. Romanised inn names are our own reading; the Japanese name is the one the inn uses.</p>
    <p><a href="https://webservice.rakuten.co.jp/" target="_blank" rel="noopener">Supported by Rakuten Developers</a></p>
    <p>Updated: {{{{UPDATED_EN}}}}</p>
  </div>
</footer>
</body>
</html>'''


def rating_line(c, t):
    """点数の出所: 英語の文を Google の日本語のクチコミで書いた宿は Google、まだの宿は楽天トラベル（2026-12-16 人の決定）"""
    g = t.get("google")
    if g:
        note = f'; {e(g["note"])}' if g.get("note") else ""
        return f'Google Maps rating {e(g["score"])} from {g["count"]:,} reviews (as of {en_date(g["checked"])}{note}).'
    rv, r = c["review"], c["rating"]
    return (f'Rakuten Travel rating {e(rv["score"])} from {rv["count"]:,} reviews, dinner {float(r["dinner"]):.2f} '
            f'(as of {en_date(rv["checked"])}).')


def read_line(c, t):
    g = t.get("google")
    if g:
        return f'We read {e(g["read"])}.'
    rv = c["review"]
    recent = t.get("recent_en") or (f'{rv["recent"]} from the last 2 years' if isinstance(rv["recent"], int) else "")
    return (f"We read the Rakuten Travel reviews, including {e(recent)}." if recent
            else "We read the recent Rakuten Travel reviews.")


def inn_body(c, t, h):
    rows = "".join(f'<div class="row"><dt>{k}</dt><dd>{e(t[f])}</dd></div>'
                   for k, f in (("Solo", "solo"), ("Getting there", "access")) if t.get(f))
    sub = "h3" if h == "h2" else "h2"
    return f'''<{sub} class="sec">What guests keep praising</{sub}>
  <ul class="good">{"".join(f"<li>{e(g)}</li>" for g in t["good"])}</ul>
  <{sub} class="sec">Might not suit you if…</{sub}>
  <ul class="caveat">{"".join(f"<li>{e(x)}</li>" for x in t["caveat"])}</ul>
  <dl>{rows}</dl>'''


def build_en(*, site_url, prefs, cand_map, today, lastmod):
    """返り値: (pages, mods, pairs)。pages: パス → HTML、mods: URL → 更新日、pairs: 日本語の URL → 英語の URL"""
    pages, mods, pairs = {}, {}, {}
    by_slug = {p["slug"]: p for p in prefs}
    features = []
    for en in load_en():
        p = by_slug[en["slug"]]
        slug = en["slug"]
        url = f"{site_url}en/{slug}/"
        ja_url = f"{site_url}{slug}/"
        cands = [c for c in p["candidates"] if str(c["hotelNo"]) in en["inns"] and c.get("review")]
        features.append((en, p, len(cands)))
        sections = []
        for area in p["areas"] or [""]:
            cs = [c for c in cands if c.get("area", "") == area] if area else cands
            if not cs:
                continue
            head = f'<h2 class="sec">{e(en["areas"].get(area, area))}<span> {len(cs)}</span></h2>' if area else ""
            cards = []
            for c in cs:
                no = str(c["hotelNo"])
                t = en["inns"][no]
                cards.append(f'''<article class="cand" id="h{e(no)}">
  <h3 class="cn" lang="en">{e(display_name(t, c))}</h3>
  <p class="cw"><span lang="ja">{e(c["name"])}</span> · {e(t["where"])}</p>
  <p class="cr">{e(t["lead"])}</p>
  <div class="cm"><span>{rating_line(c, t)}</span></div>
  <p class="more"><a href="h{e(no)}/">Read the summary →</a></p>
</article>''')
            sections.append(head + "".join(cards))
        steps = "".join(
            f'<div class="step"><div class="bar" style="width:{max(40, int(160 * (n / p["funnel"][0][0]) ** 0.5))}px">{n:,}</div>'
            f'<div class="lbl">{e(label)}</div></div>'
            for (n, _), label in zip(p["funnel"], en["funnel"])) if len(en["funnel"]) == len(p["funnel"]) else ""
        # 日本語版の段が変わって英語の段と数が合わない時は、絞り込みの段を出さない（古い説明を出さない）
        body = f'''<main class="wrap">
  <p class="crumb"><a href="../">Yado Kuchikomi</a> &gt; {e(en["short"])}</p>
  <h1 class="ph1">{e(en["title"])}</h1>
  <p class="count">{p["funnel"][0][0]:,} inns → {len(cands)} (researched {en_date(p["checked"])})</p>
  {"".join(f"<p>{e(x)}</p>" for x in en["intro"])}
  <h2 class="sec">Before you book</h2>
  <ul class="caveat">{"".join(f"<li>{e(x)}</li>" for x in en["before_you_book"])}</ul>
  {f'<h2 class="sec">How we chose</h2><div class="funnel">{steps}</div>' if steps else ""}
  {"".join(sections)}
</main>'''
        crumbs = [("Yado Kuchikomi", f"{site_url}en/"), (en["short"], url)]
        title = f'{en["title"]} | {len(cands)} inns chosen from guest reviews | Yado Kuchikomi'
        desc = (f'{len(cands)} small ryokan, minshuku and pensions on the Seto Inland Sea islands, chosen from '
                f'{p["funnel"][0][0]} by reading Japanese guest reviews: what guests praise, what might not suit you, how to get there.')
        pages[f"en/{slug}/index.html"] = layout(site_url=site_url, title=title, desc=desc, url=url, ja_url=ja_url,
                                                depth=2, body=body, crumbs=crumbs)
        mods[url] = lastmod([en["written"], p["checked"]] + [c["review"]["checked"] for c in cands], today)
        pairs[ja_url] = url

        for c in cands:
            no = str(c["hotelNo"])
            t = en["inns"][no]
            iurl = f"{url}h{no}/"
            ja_inn = f"{site_url}{cand_map[no][0]}/h{no}/" if no in cand_map else ""
            name = display_name(t, c)
            body = f'''<main class="wrap inn">
  <p class="crumb"><a href="../../">Yado Kuchikomi</a> &gt; <a href="../">{e(en["short"])}</a> &gt; {e(name)}</p>
  <h1 class="ph1">{e(name)}</h1>
  <p class="cw"><span lang="ja">{e(c["name"])}</span> · {e(t["where"])}</p>
  <p class="cr">{e(t["lead"])}</p>
  <p class="src">{rating_line(c, t)} {read_line(c, t)}</p>
  {inn_body(c, t, "h1")}
  <p class="back"><a href="../#h{e(no)}">See all {len(cands)} inns on the {e(en["short"])} page (how we chose)</a></p>
  <p class="credit-note">We have not checked tattoo rules, payment methods or whether English is spoken. See “Before you book” on the <a href="../">{e(en["short"])} page</a>.</p>
</main>'''
            crumbs = [("Yado Kuchikomi", f"{site_url}en/"), (en["short"], url), (name, iurl)]
            title = f'{name} ({c["name"]}) – guest reviews summarised | Yado Kuchikomi'
            desc = f'{t["lead"]} What guests praise and what might not suit you, from {c["review"]["count"]:,} Japanese reviews.'
            pages[f"en/{slug}/h{no}/index.html"] = layout(site_url=site_url, title=title, desc=desc, url=iurl,
                                                          ja_url=ja_inn, depth=3, body=body, crumbs=crumbs)
            mods[iurl] = lastmod([en["written"], c["review"]["checked"]], today)
            if ja_inn:
                pairs[ja_inn] = iurl

    if features:
        url = f"{site_url}en/"
        cards = "".join(
            f'<a class="pc" href="{e(en["slug"])}/"><span class="n">{e(en["short"])}</span>'
            f'<p>{p["funnel"][0][0]:,} inns → {n}. {e(en["intro"][0])}</p></a>' for en, p, n in features)
        body = f'''<div class="wrap intro">
  <p class="catch">Small Japanese inns, chosen by reading what Japanese guests say.</p>
  <p>Guest reviews of Japan's small inns — ryokan, minshuku (family guesthouses) and pensions — are mostly in Japanese. We read them and summarise, in plain English, what guests keep praising and what might not suit you.</p>
  <p>We are starting with one area. The Japanese site covers more prefectures and the Shikoku pilgrimage.</p>
  <h2 class="sec">Areas</h2>
  <div class="prefs">{cards}</div>
</div>'''
        pages["en/index.html"] = layout(
            site_url=site_url, title="Yado Kuchikomi – small Japanese inns, chosen from guest reviews",
            desc="Small ryokan, minshuku and pensions in Japan, chosen by reading Japanese guest reviews. What guests praise, what might not suit you, and how to get there.",
            url=url, ja_url=site_url, depth=1, body=body, crumbs=[("Yado Kuchikomi", url)])
        mods[url] = max(mods.values())
        pairs[site_url] = url
    return pages, mods, pairs
