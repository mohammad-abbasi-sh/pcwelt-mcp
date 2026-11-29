"""Live tests — hit the real pcwelt.de RSS feed and article pages.
Cautious: few requests.

Run:  pytest tests/test_live.py -v
Skip: pytest -m "not live"  (or set PCWELT_SKIP_LIVE=1)
"""
import json
import os
import pathlib
import sys
import unittest

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from pcwelt_mcp import server as srv

pytestmark = pytest.mark.live
SKIP = os.environ.get("PCWELT_SKIP_LIVE") == "1"


@pytest.mark.skipif(SKIP, reason="PCWELT_SKIP_LIVE=1")
class TestLive(unittest.TestCase):
    def test_latest_live(self):
        out = json.loads(srv.pcwelt_latest(limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(i["title"] and i["description"] for i in out["items"]))
        self.assertTrue(all(i["image_url"] for i in out["items"]))
        print(f"\nLIVE latest: {out['count']} items, first: {out['items'][0]['title']}")

    def test_search_live(self):
        out = json.loads(srv.pcwelt_search_news("Windows", limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        print(f"\nLIVE search 'Windows': {out['total_results']} hits")

    def test_by_topic_live(self):
        out = json.loads(srv.pcwelt_by_topic("Laptops", limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all("laptops" in [t.casefold() for t in i["topics"]]
                            for i in out["items"]))
        print(f"\nLIVE by_topic Laptops: {out['count']} items")

    def test_topics_live(self):
        out = json.loads(srv.pcwelt_topics())
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 5)
        self.assertTrue(all(t["count"] >= 1 for t in out["topics"]))
        print(f"\nLIVE topics: {out['count']} topics")

    def test_downloads_live(self):
        out = json.loads(srv.pcwelt_downloads(limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(i["is_download"] for i in out["items"]))
        self.assertTrue(all(i.get("version") for i in out["items"]))
        print(f"\nLIVE downloads: {out['count']} items, first: {out['items'][0]['title']}")

    def test_get_article_live(self):
        head = json.loads(srv.pcwelt_latest(limit=10))
        self.assertNotIn("error", head)
        news = [i for i in head["items"] if not i["is_download"]]
        self.assertTrue(news)
        url = news[0]["link"]
        out = json.loads(srv.pcwelt_get_article(url))
        self.assertNotIn("error", out)
        self.assertEqual(out["url"], url)
        if not out["paywalled"]:
            self.assertGreater(out["word_count"], 100)
            self.assertTrue(out["author"])
        print(
            f"\nLIVE article: {out['title']!r} — {out['word_count']} words, "
            f"author {out['author']!r}, paywalled={out['paywalled']}"
        )

    def test_health_live(self):
        out = json.loads(srv.pcwelt_health())
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["http_status"], 200)
        print(f"\nLIVE health: {out}")


if __name__ == "__main__":
    unittest.main()
