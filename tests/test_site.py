"""ネットにつながないテスト: データの形と、作ったページの中身を確かめる。"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_site  # noqa: E402

NEED = ["id", "name", "pref", "area", "kind", "marks", "added", "lead", "rating", "good", "caveat", "access", "link"]
PREF_NEED = ["slug", "pref", "checked", "status", "areas", "funnel", "candidates"]
CAND_NEED = ["hotelNo", "name", "place", "lead", "rating", "access", "link"]


class TestData(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "data", "yado.json"), encoding="utf-8") as f:
            self.items = json.load(f)

    def test_fields(self):
        ids = set()
        for y in self.items:
            for k in NEED:
                self.assertIn(k, y, f'{y.get("id")} に {k} がない')
            self.assertNotIn(y["id"], ids, f'id が重なっている: {y["id"]}')
            ids.add(y["id"])
            self.assertIn(y["kind"], ("田舎の宿", "遍路の宿"))
            for m in y["marks"]:
                self.assertIn(m, build_site.MARKS)

    def test_links_are_rakuten_affiliate(self):
        # リンクは人が楽天アフィリエイトで作ったものだけ（台帳 affiliate-ops/data/ledger.csv と同じもの）
        for y in self.items:
            if y["link"]:
                self.assertTrue(y["link"].startswith("https://hb.afl.rakuten.co.jp/"), y["id"])
            else:
                self.assertTrue(y.get("note"), f'{y["id"]}: リンクが無い宿は note に予約の仕方を書く')


class TestPrefs(unittest.TestCase):
    def test_prefs(self):
        prefs = build_site.load_prefs()
        self.assertTrue(prefs)
        images = build_site.load_images()
        for p in prefs:
            for k in PREF_NEED:
                self.assertIn(k, p, f'{p.get("slug")} に {k} がない')
            nums = [n for n, _ in p["funnel"]]
            self.assertEqual(nums, sorted(nums, reverse=True), f'{p["slug"]}: 絞り込みの数が減っていない')
            self.assertEqual(nums[-1], len(p["candidates"]), f'{p["slug"]}: 最後の段の数と候補の数が違う')
            for c in p["candidates"]:
                for k in CAND_NEED:
                    self.assertIn(k, c, f'{p["slug"]} {c.get("name")} に {k} がない')
                if p["areas"]:
                    self.assertIn(c["area"], p["areas"])
                if c["link"]:
                    self.assertTrue(c["link"].startswith("https://hb.afl.rakuten.co.jp/"))
                self.assertIn(str(c["hotelNo"]), images, f'{c["name"]} の画像が data/rakuten.json にない')
                rv = c.get("review")
                if rv:
                    for k in ("checked", "score", "count", "recent", "good", "caveat"):
                        self.assertIn(k, rv, f'{c["name"]} のクチコミのまとめに {k} がない')
                    self.assertTrue(rv["good"], c["name"])

    def test_own_photos(self):
        for y in json.load(open(os.path.join(ROOT, "data", "yado.json"), encoding="utf-8")):
            ph = y.get("photo")
            if ph:
                self.assertTrue(ph["file"].startswith("assets/photos/"), y["id"])
                self.assertTrue(os.path.exists(os.path.join(ROOT, "site", ph["file"])), ph["file"])
                self.assertIn("撮影", ph["caption"])

    def test_images_are_rakuten(self):
        for no, v in build_site.load_images().items():
            if v.get("image"):
                self.assertTrue(v["image"].startswith("https://img.travel.rakuten.co.jp/"), no)


class TestCards(unittest.TestCase):
    def test_chain(self):
        import copy
        import make_cards
        p = copy.deepcopy(next(x for x in build_site.load_prefs() if x["slug"] == "wakayama"))
        for c in p["candidates"]:
            c.pop("three", None)
            c.pop("pick", None)
        self.assertEqual(make_cards.chain(p), [623, 13])
        for c in p["candidates"][:3]:
            c["three"] = True
        self.assertEqual(make_cards.chain(p), [623, 13, 3])
        p["candidates"][0]["pick"] = "x"
        self.assertEqual(make_cards.chain(p), [623, 13, 3, 1])
        self.assertEqual(make_cards.chain(p, 1), [623])
        self.assertEqual(make_cards.chain(p, 2), [623, 13])
        self.assertEqual(make_cards.chain(p, 3), [623, 13, 3])
        self.assertNotIn(p["candidates"][0]["name"], make_cards.note(p, 3))
        self.assertIn(p["candidates"][0]["name"], make_cards.note(p, 4))
        for slug in ("niigata", "yamaguchi", "wakayama", "kanagawa"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "data", "geo", f"{slug}.json")))


class TestThreeFirst(unittest.TestCase):
    def test_three_on_top(self):
        out = build_site.build(tempfile.mkdtemp())
        with open(os.path.join(out, "wakayama", "index.html"), encoding="utf-8") as f:
            page = f.read()
        p = next(x for x in build_site.load_prefs() if x["slug"] == "wakayama")
        ids = [f'id="h{c["hotelNo"]}"' for c in p["candidates"]]
        order = sorted(ids, key=page.index)
        three = [f'id="h{c["hotelNo"]}"' for c in p["candidates"] if c.get("three")]
        self.assertEqual(set(order[:len(three)]), set(three))
        pick = [f'id="h{c["hotelNo"]}"' for c in p["candidates"] if c.get("pick")]
        self.assertEqual(order[0], pick[0])
        for i in ids:
            self.assertEqual(page.count(i), 1)


class TestBuild(unittest.TestCase):
    def test_page(self):
        out = build_site.build(os.path.join(tempfile.mkdtemp(), "_site"))
        with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertNotIn("{{", page)
        for y in build_site.load():
            self.assertIn(y["name"], page)          # 宿の名前が HTML に書き込まれている（検索対策）
        self.assertIn("PR（楽天アフィリエイト）", page)
        self.assertIn('rel="canonical" href="https://uniiqcode.com/yado-kuchikomi/"', page)
        self.assertTrue(os.path.exists(os.path.join(out, "sitemap.xml")))
        self.assertTrue(os.path.exists(os.path.join(out, "manifest.webmanifest")))
        self.assertIn("Supported by Rakuten Developers", page)
        self.assertIn("<figcaption>楽天トラベル</figcaption>", page)   # 写真の左下のクレジット
        for p in build_site.load_prefs():
            with open(os.path.join(out, p["slug"], "index.html"), encoding="utf-8") as f:
                sub = f.read()
            self.assertNotIn("{{", sub)
            self.assertIn('id="candidates"', sub)   # Threads から候補の一覧へ直接飛ぶ
            self.assertIn(f'rel="canonical" href="https://uniiqcode.com/yado-kuchikomi/{p["slug"]}/"', sub)
            for c in p["candidates"]:
                self.assertIn(c["name"], sub)
        self.assertTrue(os.path.exists(os.path.join(out, "henro", "index.html")))


class TestInnPages(unittest.TestCase):
    """宿ごとのページ（検索対策。2026-12-16）"""

    @classmethod
    def setUpClass(cls):
        cls.out = build_site.build(os.path.join(tempfile.mkdtemp(), "_site"))
        cls.prefs = build_site.load_prefs()
        cls.items = build_site.load()
        cls.cand, cls.yado = build_site.inn_paths(cls.prefs, cls.items)
        with open(os.path.join(cls.out, "sitemap.xml"), encoding="utf-8") as f:
            cls.sitemap = f.read()

    def read(self, path):
        with open(os.path.join(self.out, path, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_reviewed_candidates_have_a_page(self):
        for p in self.prefs:
            for c in p["candidates"]:
                no = str(c["hotelNo"])
                if not c.get("review"):
                    continue
                path = f"{self.cand[no][0]}/h{no}/"
                page = self.read(path)
                self.assertIn(f'<h1 class="ph1">{build_site.e(c["name"])}</h1>', page)
                self.assertIn(f'rel="canonical" href="{build_site.SITE_URL}{path}"', page)
                self.assertIn("PR（楽天アフィリエイト）" if c["link"] else "楽天トラベルで見る", page)
                self.assertIn("広告（PR）", page)
                self.assertNotIn('name="robots"', page)
                self.assertIn(f"<loc>{build_site.SITE_URL}{path}</loc>", self.sitemap)
                self.assertLessEqual(page.count('class="ph"'), 1, f"{c['name']}: 写真が2回出ている")

    def test_one_page_per_hotel(self):
        locs = [l for l in self.sitemap.split("<loc>")[1:]]
        self.assertEqual(len(locs), len(set(locs)))

    def test_introduced_inns_have_a_page(self):
        for y in self.items:
            path = self.yado[y["id"]]
            self.assertIn(build_site.e(y["name"]), self.read(path))
            self.assertIn(f"<loc>{build_site.SITE_URL}{path}</loc>", self.sitemap)

    def test_no_stage_pages_in_sitemap(self):
        self.assertNotRegex(self.sitemap, r"/s\d+/</loc>")

    def test_lastmod_not_in_future(self):
        import re
        today = build_site.datetime.datetime.now(build_site.JST).date().isoformat()
        for d in re.findall(r"<lastmod>([^<]+)</lastmod>", self.sitemap):
            self.assertLessEqual(d, today)

    def test_breadcrumbs(self):
        no = next(iter(self.cand))
        page = self.read(f"{self.cand[no][0]}/h{no}/")
        self.assertIn('"BreadcrumbList"', page)


class TestEnglish(unittest.TestCase):
    """英語版（/en/。2026-12-16 瀬戸内海の島で試す）"""

    @classmethod
    def setUpClass(cls):
        cls.out = build_site.build(os.path.join(tempfile.mkdtemp(), "_site"))

    def read(self, path):
        with open(os.path.join(self.out, path, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_every_inn_has_english_text(self):
        import build_en
        prefs = {p["slug"]: p for p in build_site.load_prefs()}
        for en in build_en.load_en():
            for c in prefs[en["slug"]]["candidates"]:
                if not c.get("review"):
                    continue
                no = str(c["hotelNo"])
                if no not in en["inns"]:   # 英語がまだ無い宿は英語版に出さない（公開を止めない）
                    continue
                t = en["inns"][no]
                self.assertTrue(t["name"] or t.get("label"), no)
                self.assertTrue(t["good"] and t["caveat"], no)
                page = self.read(f'en/{en["slug"]}/h{no}')
                self.assertIn('<html lang="en">', page)
                self.assertIn(build_site.e(c["name"]), page)   # 日本語の名前も出す

    def test_no_affiliate_links_or_rakuten_photos(self):
        import glob
        for f in glob.glob(os.path.join(self.out, "en", "**", "index.html"), recursive=True):
            with open(f, encoding="utf-8") as fh:
                page = fh.read()
            self.assertNotIn("hb.afl.rakuten.co.jp", page)
            self.assertNotIn("img.travel.rakuten.co.jp", page)
            self.assertNotIn("{{", page)

    def test_hreflang_both_ways(self):
        ja = self.read("setouchi")
        en = self.read("en/setouchi")
        self.assertIn('hreflang="en" href="https://uniiqcode.com/yado-kuchikomi/en/setouchi/"', ja)
        self.assertIn('hreflang="ja" href="https://uniiqcode.com/yado-kuchikomi/setouchi/"', en)
        self.assertIn(">English</a>", ja)


class TestXImage(unittest.TestCase):
    def test_rows_by_stage(self):
        import make_x_image
        p = {"pref": "例県", "funnel": [[100, "全部"], [5, "候補"]],
             "candidates": [{"name": "A", "three": True, "pick": True},
                            {"name": "B", "three": True}, {"name": "C", "three": True},
                            {"name": "D"}, {"name": "E"}]}
        self.assertEqual([n for n, _ in make_x_image.rows(p, 2)], [100, 5])
        self.assertEqual([n for n, _ in make_x_image.rows(p, 3)], [100, 5, 3])
        self.assertEqual(make_x_image.rows(p, 4)[-1], (1, "決めた宿: A"))
        self.assertEqual(make_x_image.title(p, 2), "例県 100軒から5軒へ")
        self.assertEqual(make_x_image.title(p, 4), "例県 100軒から1軒へ")


if __name__ == "__main__":
    unittest.main()
