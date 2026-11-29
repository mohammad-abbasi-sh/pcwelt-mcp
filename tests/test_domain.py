"""Offline tests — parse the recorded PC-WELT fixtures only,
no network.

Run:  pytest tests/test_domain.py -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from pcwelt_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestParseRss(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_rss(_read("feed.xml"))
        self.items = self.feed["items"]

    def test_feed_shape(self):
        self.assertEqual(self.feed["count"], 20)
        self.assertEqual(len(self.items), 20)
        self.assertEqual(self.feed["feed_title"], "PC-WELT")

    def test_first_item_fields(self):
        first = self.items[0]
        self.assertEqual(first["title"], "SmartFTP")
        self.assertTrue(first["link"].startswith("https://www.pcwelt.de/article/"))
        self.assertTrue(first["description"])
        self.assertTrue(first["published"].endswith("+00:00"))
        self.assertTrue(first["topic"])
        self.assertTrue(first["section"])
        self.assertTrue((first["image_url"] or "").startswith(
            "https://www.pcwelt.de/wp-content/uploads/"
        ))

    def test_teaser_is_first_paragraph_not_full_html(self):
        # The feed description is the FULL article HTML (~9,900
        # chars) — only the lead paragraph is returned.
        news = [i for i in self.items if not i["is_download"]][0]
        self.assertLess(len(news["description"]), 1000)
        self.assertNotIn("<div", news["description"])
        self.assertTrue(news["description"].startswith(
            "Morgen endet die Black-Friday-Woche"
        ))

    def test_categories_split_and_deduped(self):
        # "Computer Components, Graphics Cards" is ONE <category>
        # element holding two topics, and every tag is duplicated.
        zotac = [i for i in self.items if "ZOTAC" in i["title"]][0]
        self.assertIn("Computer Components", zotac["topics"])
        self.assertIn("Graphics Cards", zotac["topics"])
        self.assertEqual(len(zotac["topics"]), len(set(zotac["topics"])))

    def test_topics_present(self):
        topics = {i["topic"] for i in self.items}
        self.assertIn("Personal Software", topics)
        self.assertIn("Laptops", topics)
        self.assertIn("Smart Home", topics)

    def test_no_offsite_links(self):
        self.assertTrue(all(
            i["link"].startswith("https://www.pcwelt.de/")
            for i in self.items
        ))

    def test_no_author_in_feed(self):
        # The feed carries no dc:creator — the author comes from
        # the article page's JSON-LD only.
        self.assertTrue(all("author" not in i for i in self.items))

    def test_dedupe_sort_newest_first(self):
        merged = dom.dedupe_sort(self.items * 2)
        self.assertEqual(len(merged), 20)
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_invalid_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_rss("<not xml")
        with self.assertRaises(ValueError):
            dom.parse_rss("<html><body>not a feed</body></html>")


class TestDownloadsInFeed(unittest.TestCase):
    def setUp(self):
        self.items = dom.dedupe_sort(
            dom.parse_rss(_read("feed.xml"))["items"]
        )
        self.downloads = [i for i in self.items if i["is_download"]]

    def test_download_count(self):
        self.assertEqual(len(self.downloads), 4)

    def test_download_fields(self):
        smartftp = [i for i in self.downloads if i["title"] == "SmartFTP"][0]
        self.assertEqual(smartftp["version"], "10.0 Build 3336")
        self.assertEqual(smartftp["software_type"], "Shareware")
        self.assertEqual(smartftp["language"], "Deutsch")
        self.assertEqual(smartftp["updated"], "29-11-2026, 00:00")

    def test_news_items_are_not_downloads(self):
        news = [i for i in self.items if not i["is_download"]]
        self.assertEqual(len(news), 16)
        self.assertTrue(all("version" not in i for i in news))


class TestSearchAndFilters(unittest.TestCase):
    def setUp(self):
        self.items = dom.dedupe_sort(
            dom.parse_rss(_read("feed.xml"))["items"]
        )

    def test_search_title(self):
        found = dom.search_items(self.items, "Black Friday")
        self.assertGreaterEqual(len(found), 1)
        self.assertTrue(all(
            "black friday" in (i["title"] + i["description"]).casefold()
            for i in found
        ))

    def test_search_topic(self):
        found = dom.search_items(self.items, "Laptops")
        self.assertGreaterEqual(len(found), 1)

    def test_search_empty_query(self):
        with self.assertRaises(ValueError):
            dom.search_items(self.items, "   ")

    def test_search_no_hits(self):
        self.assertEqual(dom.search_items(self.items, "zzqqxx-no-such-word"), [])

    def test_by_topic(self):
        laptops = dom.items_by_topic(self.items, "Laptops")
        self.assertEqual(len(laptops), 4)
        self.assertTrue(all("laptops" in [t.casefold() for t in i["topics"]]
                            for i in laptops))
        # Case-insensitive.
        self.assertEqual(
            len(dom.items_by_topic(self.items, "laptops")), len(laptops)
        )

    def test_by_topic_split_category(self):
        gfx = dom.items_by_topic(self.items, "Graphics Cards")
        self.assertGreaterEqual(len(gfx), 1)

    def test_by_topic_empty(self):
        with self.assertRaises(ValueError):
            dom.items_by_topic(self.items, " ")

    def test_topics_with_counts(self):
        topics = dom.topics_with_counts(self.items)
        self.assertGreaterEqual(len(topics), 10)
        self.assertEqual(topics[0]["count"], 4)
        self.assertIn(topics[0]["topic"], ("Laptops", "Personal Software"))
        counts = [t["count"] for t in topics]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(sum(counts), 37)

    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(1), 1)
        self.assertEqual(dom.validate_limit(20), 20)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(21)


class TestParseArticle(unittest.TestCase):
    def test_news_article(self):
        art = dom.parse_article(
            _read("article-news.html"),
            "https://www.pcwelt.de/article/3281698/"
            "zotac-geforce-rtx-5080-20th-anniversary-edition-"
            "gewinnspiel-black-friday-aktion-le.html",
        )
        self.assertEqual(
            art["title"],
            "Gewinne bis morgen eine limitierte ZOTAC GeForce RTX 5080 "
            "im Wert von rund 2.500 Euro",
        )
        self.assertEqual(art["author"], "Dennis Steimels")
        self.assertEqual(art["section"], "Graphics Cards")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["paywalled"])
        self.assertFalse(art["teaser_only"])
        self.assertGreater(art["word_count"], 500)
        # The affiliate disclosure must NOT leak into the body.
        self.assertNotIn("Wenn Sie über Links", art["body"])
        self.assertIn("Black-Friday-Woche", art["body"])

    def test_download_article(self):
        art = dom.parse_article(
            _read("article-download.html"),
            "https://www.pcwelt.de/article/1084317/ftp-client-smartftp.html",
        )
        self.assertEqual(art["title"], "SmartFTP")
        self.assertEqual(art["author"], "Ralf Buchner")
        self.assertEqual(art["kind"], "download")
        self.assertEqual(art["version"], "10.0 Build 3336")
        self.assertEqual(art["software_type"], "Shareware")
        self.assertFalse(art["paywalled"])
        self.assertGreater(art["word_count"], 100)

    def test_paywalled_article(self):
        # Synthetic fixture: a PC-WELT Plus page whose JSON-LD
        # articleBody is empty and whose <article> holds only the
        # affiliate disclosure — the defensive paywall branch (no
        # real Plus article could be sampled; both live articles
        # were free).
        art = dom.parse_article(_read("article-paywalled.html"))
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["body"], art["description"])
        self.assertIn("Nur für Mitglieder", art["body"])

    def test_no_article_body(self):
        with self.assertRaises(ValueError):
            dom.parse_article("<html><body><p>no article here</p></body></html>")


if __name__ == "__main__":
    unittest.main()
