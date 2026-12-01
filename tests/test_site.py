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
