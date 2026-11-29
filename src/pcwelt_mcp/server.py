"""MCP server: unofficial read-only access to PC-WELT
(pcwelt.de), one of Germany's biggest tech magazines — via its
official WordPress RSS feed (/feed/, 20 items) and article pages
(full text from the JSON-LD Article block's articleBody, with the
server-rendered <article> paragraphs as fallback). No key, no
login."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for PC-WELT (pcwelt.de), one of
Germany's biggest tech magazines — via its official WordPress
RSS feed (no key, no login) and article pages. The latest tech
news (the main feed, 20 items, newest first), keyword search
across the main feed (title + teaser + topics), stories by topic
(the feed's <category> tags, split on commas: Laptops, Smart
Home, Mobile, Computer Components, Graphics Cards, Personal
Software, …), the topics in today's feed, the latest software
downloads (the feed items whose description carries a
download_wrapper: version, update date, software type and
language), and full article text (the JSON-LD Article block's
articleBody — a news article sampled 523 words; the
server-rendered <article> paragraphs are the fallback, with the
affiliate disclosure filtered out). There are no per-section
feeds (/news/feed, /tests/feed and /ratgeber/feed all redirect
to the same main feed), so topics are filtered from the main
feed. The feed carries no author, so the author comes from the
article page's JSON-LD and is returned by pcwelt_get_article
only. A PC-WELT Plus page is reported as paywalled=true with
the teaser only, never fabricated text — note the paywall
branch is defensive: no paywalled article could be sampled
(both sampled articles were free, the feed carries no premium
flag; the feed's "Plus" hits are product names).
Built by Mohammad Abbasi (mohammad-abbasi-sh) — https://almanibama.ir · \
https://mabbasi.ir — Germany MCP factory.\
"""


_SOURCE = "pcwelt.de"
_DISCLAIMER = "Unofficial read-only data from PC-WELT's public RSS feed and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("pcwelt-mcp", instructions=INSTRUCTIONS)


def _main_feed(limit: int) -> dict:
    """Fetch the main PC-WELT RSS feed (/feed/, 20 items), newest
    first, capped."""
    parsed = _dom.parse_rss(_http.fetch_feed(_dom.MAIN_FEED))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "count": min(limit, len(merged)),
        "items": merged[:limit],
    }


@mcp.tool()
def pcwelt_latest(limit: int = 10) -> str:
    """Top PC-WELT tech news (the official main RSS feed, 20
    items), newest first. limit: 1..20 (default 10). Every item
    carries a title, a per-article link for pcwelt_get_article,
    a teaser (the first paragraph), topics (the feed's
    <category> tags), section, an image URL and publish time.
    Download items carry is_download=true plus version,
    software_type, language and update date."""
    try:
        lim = _dom.validate_limit(limit)
        out = _main_feed(lim)
    except (_http.PCWeltError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def pcwelt_search_news(query: str, limit: int = 10) -> str:
    """Search PC-WELT news by keyword (title + teaser + topics)
    across the official main RSS feed (20 items). query: free
    text, e.g. "Black Friday" or "Windows 11". limit: 1..20
    (default 10). Newest first, de-duplicated by link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        parsed = _dom.parse_rss(_http.fetch_feed(_dom.MAIN_FEED))
        found = _dom.search_items(
            _dom.dedupe_sort(parsed["items"]), query.strip()
        )
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.PCWeltError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def pcwelt_by_topic(topic: str, limit: int = 10) -> str:
    """Newest PC-WELT stories on one topic (the feed's
    <category> tag, e.g. "Laptops", "Smart Home", "Mobile",
    "Graphics Cards", "Personal Software"). topic: matched
    exactly, case-insensitively. limit: 1..20 (default 10).
    Items carry title, link (a per-article URL for
    pcwelt_get_article), teaser, topics, section, image URL and
    publish time."""
    try:
        if not (topic or "").strip():
            return _ok({"error": "topic must not be empty"})
        lim = _dom.validate_limit(limit)
        parsed = _dom.parse_rss(_http.fetch_feed(_dom.MAIN_FEED))
        found = _dom.items_by_topic(
            _dom.dedupe_sort(parsed["items"]), topic.strip()
        )
        out = {
            "topic": topic.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.PCWeltError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def pcwelt_topics() -> str:
    """The topics in today's PC-WELT main feed, with how many
    stories each carries — most stories first. Use
    pcwelt_by_topic to read one topic's stories."""
    try:
        parsed = _dom.parse_rss(_http.fetch_feed(_dom.MAIN_FEED))
        topics = _dom.topics_with_counts(
            _dom.dedupe_sort(parsed["items"])
        )
        out = {
            "total_results": len(topics),
            "count": len(topics),
            "topics": topics,
        }
    except (_http.PCWeltError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def pcwelt_downloads(limit: int = 10) -> str:
    """Latest software downloads from PC-WELT (the feed items
    whose description carries a download box), newest first.
    limit: 1..20 (default 10). Every item carries the software
    name, the version (e.g. "10.0 Build 3336"), the update date,
    software type (e.g. "Shareware") and language, plus the
    download page link. These are download pages, not files —
    use pcwelt_get_article to read one download page's full
    text."""
    try:
        lim = _dom.validate_limit(limit)
        parsed = _dom.parse_rss(_http.fetch_feed(_dom.MAIN_FEED))
        merged = _dom.dedupe_sort(parsed["items"])
        downloads = [it for it in merged if it.get("is_download")]
        out = {
            "feed_title": parsed["feed_title"],
            "total_results": len(downloads),
            "count": min(lim, len(downloads)),
            "items": downloads[:lim],
        }
    except (_http.PCWeltError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def pcwelt_get_article(url: str) -> str:
    """Full text of one PC-WELT article page (the JSON-LD
    Article block's articleBody; the server-rendered <article>
    paragraphs are the fallback). url: a pcwelt.de article URL,
    e.g. from pcwelt_latest
    (/article/<id>/<slug>.html). Returns title, author, publish
    time, the section (from the page's JSON-LD), body text and
    its word count. A PC-WELT Plus page returns paywalled=true
    with only the teaser as body — the full text needs a
    subscription. Download pages return kind="download" with
    the version metadata. Feed URLs, the home page and off-site
    links are refused. Nothing is ever fabricated."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        paywalled = article["paywalled"]
        note = ""
        if paywalled:
            note = (
                "This article is paywalled (PC-WELT Plus): only the "
                "teaser is available; the full text needs a subscription."
            )
        elif article["teaser_only"]:
            note = (
                "Only the teaser is available for this item; the teaser "
                "is the whole freely available text."
            )
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "section": article["section"],
            "kind": article["kind"],
            "paywalled": paywalled,
            "teaser_only": article["teaser_only"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "note": note,
        }
        for key in ("version", "updated", "software_type", "language"):
            if key in article:
                out[key] = article[key]
    except (_http.PCWeltError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def pcwelt_health() -> str:
    """Check whether the PC-WELT RSS feed is reachable right
    now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall
    or rate limit) or error, plus the HTTP status and the probed
    URL. One polite request; it does not fetch any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())
