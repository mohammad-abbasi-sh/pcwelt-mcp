"""Domain logic: shape PC-WELT's official WordPress RSS feed and
article pages into compact dicts (stdlib only).

Data source: the official PC-WELT RSS feed (no key, no login) —
https://www.pcwelt.de/feed/ (20 items, newest first; the /feed/
URL 301-redirects to the canonical https://www.pcwelt.de/feed)
— plus article pages, whose full text lives in the JSON-LD
Article block's articleBody (verified live 2026-11-29: 523
words on a news article, 1,871 chars on a download page).

Honest limitations (verified live 2026-11-29):
- There are NO per-section feeds: /news/feed, /tests/feed and
  /ratgeber/feed all 301-redirect to the SAME main feed (20
  identical items); /downloads/feed 301-redirects to the
  /downloads landing page, not a feed. Topics come from the
  feed's <category> tags, so pcwelt_by_topic filters the main
  feed in memory.
- Each <category> element can hold several comma-separated
  topics ("Computer Components, Graphics Cards") AND every
  category tag is duplicated in the XML — topics are split on
  commas and de-duplicated, preserving order.
- The feed carries NO author (no dc:creator) — the author comes
  from the article page's JSON-LD (Person name) and is returned
  by pcwelt_get_article only. There is no by_author tool.
- The feed description is the FULL article HTML (a news item's
  description ran ~9,900 chars) — the teaser is the first
  non-empty <p> text, never the whole HTML.
- 4 of the 20 feed items are software downloads (their
  description carries a download_wrapper div with Version /
  Update / Softwaretyp / Sprache) — pcwelt_downloads filters
  those and exposes the version metadata.
- Feed links are canonical already (no tracking params);
  article URLs are /article/<id>/<slug>.html. Download pages
  share the same /article/ shape.
- PAYWALL (defensive, unverified): no "PC-WELT Plus" marker
  appeared on either sampled article (both free) and the feed
  carries no premium flag — the 3 "Plus" hits in the feed are
  product names ("Logitech Plus Tastatur", "Fire TV-Soundbar
  Plus"). No paywalled article could be sampled. If a page
  carries a Plus / members-only marker AND its JSON-LD
  articleBody is empty AND the <article> body is empty after
  filtering, get_article returns paywalled=true with only the
  teaser — never fabricated text. The branch is implemented
  and unit-tested with a synthetic fixture, and the README
  says so.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

BASE = "https://www.pcwelt.de"
MAIN_FEED = f"{BASE}/feed/"
FEEDS = (MAIN_FEED,)


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (the feed carries 20 items)."""
    if not 1 <= limit <= 20:
        raise ValueError(f"limit out of range: {limit} (expected 1..20)")
    return limit


_TAG_RE = re.compile(r"<[^>]+>")
_P_RE = re.compile(r"<p[^>]*>(.*?)</p>", re.S | re.I)
_IMG_SRC_RE = re.compile(r'<img[^>]+src="([^"]+)"', re.I)


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _rfc822(date_text: str) -> str | None:
    if not date_text:
        return None
    try:
        dt = parsedate_to_datetime(date_text.strip())
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params from a feed link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _topics_from_categories(elem) -> list:
    """Feed <category> tags: each may hold several comma-separated
    topics and every tag is duplicated in the XML — split, strip,
    de-duplicate, keep order."""
    topics: list[str] = []
    for cat in elem.findall("category"):
        raw = (cat.text or "").strip()
        if not raw:
            continue
        for part in raw.split(","):
            name = part.strip()
            if name and name not in topics:
                topics.append(name)
    return topics


_DL_FIELD_RE = {
    "version": re.compile(
        r"Version:</strong>\s*<span>([^<]+)</span>", re.I
    ),
    "updated": re.compile(
        r"Update:</strong>\s*<span>([^<]+)</span>", re.I
    ),
    "software_type": re.compile(
        r"Softwaretyp:</strong>\s*<span>([^<]+)</span>", re.I
    ),
    "language": re.compile(
        r"Sprache:</strong>\s*<span>([^<]+)</span>", re.I
    ),
}


def _download_meta(desc_html: str) -> dict:
    """Version metadata from a download item's description HTML
    (the download_wrapper div), or {} for a news item."""
    if "download_wrapper" not in desc_html:
        return {}
    meta = {}
    for key, rx in _DL_FIELD_RE.items():
        m = rx.search(desc_html)
        if m:
            meta[key] = html.unescape(m.group(1)).strip()
    return meta


def _teaser(desc_html: str) -> str:
    """First non-empty paragraph of the description HTML.

    The feed description is the FULL article HTML, so the whole
    text is never returned — only the lead paragraph.
    """
    for raw in _P_RE.findall(desc_html):
        text = _strip_tags(raw)
        if text:
            return text
    return _strip_tags(desc_html)[:500]


def compact_item(item: ET.Element) -> dict | None:
    """One RSS <item>: title, canonical link, teaser (first
    paragraph), publish time, topics (split + de-duplicated
    <category> tags), section (first topic), image URL (the
    <enclosure> image, when present) and, for downloads,
    is_download plus version metadata.

    Returns None for off-site links.
    """
    link = ""
    for child in item:
        if _local(child.tag) == "link" and (child.text or "").strip():
            link = canonical_link(child.text.strip())
            break
    if not link.startswith("https://www.pcwelt.de/"):
        return None
    title = ""
    desc_html = ""
    published = None
    image_url = None
    for child in item:
        name = _local(child.tag)
        if name == "title":
            title = html.unescape((child.text or "").strip())
        elif name == "description":
            desc_html = child.text or ""
        elif name == "pubDate":
            published = _rfc822(child.text or "")
        elif name == "enclosure":
            url = child.get("url") or ""
            if url:
                image_url = html.unescape(url)
    topics = _topics_from_categories(item)
    dl_meta = _download_meta(desc_html)
    if not title:
        title = _teaser(desc_html)
    out = {
        "title": title,
        "link": link,
        "description": _teaser(desc_html),
        "published": published,
        "topics": topics,
        "topic": topics[0] if topics else "",
        "section": topics[0] if topics else "",
        "image_url": image_url,
        "is_download": bool(dl_meta),
    }
    out.update(dl_meta)
    return out


def parse_rss(xml_text: str) -> dict:
    """Parse the PC-WELT RSS feed into {feed_title, count,
    items}. Raises ValueError on malformed XML or a non-RSS
    document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid RSS XML: {e}") from e
    if _local(root.tag) != "rss":
        raise ValueError("unexpected feed shape: no <rss> element")
    channel = root.find("channel")
    if channel is None:
        raise ValueError("unexpected feed shape: no <channel> element")
    title_elem = channel.find("title")
    feed_title = (
        html.unescape((title_elem.text or "").strip())
        if title_elem is not None
        else ""
    )
    items = []
    for item in channel.findall("item"):
        compacted = compact_item(item)
        if compacted is not None:
            items.append(compacted)
    return {
        "feed_title": feed_title,
        "count": len(items),
        "items": items,
    }


_LD_JSON_RE = re.compile(
    r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>',
    re.S | re.I,
)
_ARTICLE_RE = re.compile(r"<article[^>]*>(.*?)</article>", re.S | re.I)
_BLOCK_RE = re.compile(r"<(p|h2)[^>]*>(.*?)</\1>", re.S | re.I)
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
_OG_DESC_RE = re.compile(
    r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"',
    re.S | re.I,
)
# The first <article> paragraph is an affiliate disclosure
# ("Wenn Sie über Links in unseren Artikeln einkaufen, die mit
# dem 🛒-Symbol gekennzeichnet sind, erhalten wir eine kleine
# Provision …") — it is not article text.
_AFFILIATE_RE = re.compile(r"Wenn Sie über Links in unseren Artikeln einkaufen")
_PLUS_MARKERS = (
    "PC-WELT Plus",
    "pcwelt-plus",
    "nur für Plus-Mitglieder",
    "Plus-Abo",
    "ist nur für Abonnenten",
)


def _json_ld(html_text: str) -> dict:
    """Article metadata from the JSON-LD blocks: prefer the
    Article object with a non-empty articleBody; the NewsArticle
    block carries the section (articleSection) but no body."""
    article = {}
    section = ""
    for raw in _LD_JSON_RE.findall(html_text):
        try:
            data = json.loads(html.unescape(raw.strip()))
        except (ValueError, TypeError):
            continue
        blocks = data if isinstance(data, list) else data.get("@graph", [data])
        for block in blocks:
            if not isinstance(block, dict):
                continue
            btype = block.get("@type")
            if btype == "Article" and (block.get("articleBody") or "").strip():
                article = block
            if btype == "NewsArticle" and block.get("articleSection"):
                section = block["articleSection"]
            if btype == "Article" and not section and block.get("articleSection"):
                section = block["articleSection"]
    if not article:
        return {}
    author = article.get("author")
    author_name = ""
    if isinstance(author, dict):
        author_name = author.get("name") or ""
    elif isinstance(author, list) and author:
        first = author[0]
        if isinstance(first, dict):
            author_name = first.get("name") or ""
        elif isinstance(first, str):
            author_name = first
    elif isinstance(author, str):
        author_name = author
    return {
        "headline": (article.get("headline") or "").strip(),
        "body": (article.get("articleBody") or "").strip(),
        "author": author_name.strip(),
        "published": (article.get("datePublished") or "").strip() or None,
        "section": section,
        "word_count": article.get("wordCount"),
    }


def _page_title(html_text: str) -> str:
    match = _TITLE_RE.search(html_text)
    if not match:
        return ""
    title = _strip_tags(match.group(1))
    return re.sub(r"\s*\|\s*PC-WELT\s*$", "", title, flags=re.I)


def _ssr_body(html_text: str, title: str, description: str, author: str = "") -> str:
    """Body text from the server-rendered <article> blocks, in
    document order: <p> paragraphs plus <h2> subheadings (kept
    as their own lines).

    Filters out the affiliate disclosure paragraph, photo
    captions ("Foto:"), byline fragments (bare author-name
    tokens), repeats of the title / description, and
    de-duplicates identical paragraphs. Raises ValueError when
    no usable body paragraphs are found.
    """
    match = _ARTICLE_RE.search(html_text)
    if not match:
        raise ValueError(
            "no article text found on this page (no <article> body) — "
            "the page may be JS-rendered or an error page"
        )
    author_tokens = {
        t.casefold() for t in re.split(r"[^A-Za-zÀ-ÿ-]+", author) if t
    }
    paras: list[str] = []
    seen: set[str] = set()
    for tag, raw in _BLOCK_RE.findall(match.group(1)):
        text = _strip_tags(raw)
        if not text:
            continue
        if tag.lower() == "h2":
            if text in seen:
                continue
            seen.add(text)
            paras.append(text)
            continue
        if text.startswith("Foto:"):
            continue  # photo caption, not article text
        if _AFFILIATE_RE.search(text):
            continue  # affiliate disclosure, not article text
        if "weiterlesen auf pcwelt.de" in text.casefold():
            continue  # WordPress tail, not article text
        if title and title in text:
            continue  # breadcrumb+headline paragraph
        if " " not in text and text.casefold() in author_tokens:
            continue  # byline fragment: a bare author-name token
        if description and text == description:
            continue  # teaser paragraph: the description again
        if description and description in text:
            continue  # caption merged with the teaser text
        if text in seen:
            continue  # repeated paragraph (teaser echo)
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (the <article> body is "
            "empty after filtering)"
        )
    return body


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from a pcwelt.de page.

    Metadata comes from the page itself: the JSON-LD Article
    block (headline, articleBody, author, datePublished) and
    the NewsArticle block's articleSection; og:description as
    the teaser; <title> (minus the " | PC-WELT" suffix) as the
    fallback title. The body comes from the JSON-LD articleBody
    when present, else from the server-rendered <article>
    paragraphs. A page carrying a PC-WELT Plus / members-only
    marker whose body is empty returns paywalled=true with only
    the teaser as body — never fabricated text. Download pages
    (download_wrapper) return kind="download" with the version
    metadata. Returns {title, description, body, author,
    published, section, word_count, teaser_only, paywalled,
    kind, ...}. Raises ValueError when no usable text is found.
    """
    ld = _json_ld(html_text)
    title = ld.get("headline") or _page_title(html_text)
    description = ""
    og = _OG_DESC_RE.search(html_text)
    if og:
        description = html.unescape(og.group(1)).strip()
    author = ld.get("author") or ""
    published = ld.get("published")
    section = ld.get("section") or ""
    kind = "download" if "download_wrapper" in html_text else "article"
    dl_meta = _download_meta(html_text) if kind == "download" else {}
    paywalled = any(marker in html_text for marker in _PLUS_MARKERS)
    ld_body = ld.get("body") or ""

    if ld_body:
        body = ld_body
        word_count = len(body.split())
        out = {
            "title": title,
            "description": description,
            "body": body,
            "author": author,
            "published": published,
            "section": section,
            "word_count": word_count,
            "teaser_only": bool(body) and body == description,
            "paywalled": False,
            "kind": kind,
        }
        out.update(dl_meta)
        return out

    try:
        body = _ssr_body(html_text, title, description, author)
    except ValueError:
        if paywalled and description:
            out = {
                "title": title,
                "description": description,
                "body": description,
                "author": author,
                "published": published,
                "section": section,
                "word_count": len(description.split()),
                "teaser_only": True,
                "paywalled": True,
                "kind": kind,
            }
            out.update(dl_meta)
            return out
        raise

    teaser_only = bool(body) and body == description
    out = {
        "title": title,
        "description": description,
        "body": body,
        "author": author,
        "published": published,
        "section": section,
        "word_count": len(body.split()),
        "teaser_only": teaser_only,
        "paywalled": False,
        "kind": kind,
    }
    out.update(dl_meta)
    return out


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title + description + topics."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or q in " ".join(it.get("topics") or []).casefold()
    ]


def items_by_topic(items: list, topic: str) -> list:
    """Newest items whose topic matches exactly,
    case-insensitively (any of the item's topics)."""
    q = (topic or "").strip().casefold()
    if not q:
        raise ValueError("topic must not be empty")
    return [
        it for it in items
        if q in [t.casefold() for t in it.get("topics") or []]
    ]


def topics_with_counts(items: list) -> list:
    """Distinct topics in the feed, with their story counts, most
    stories first."""
    counts: dict[str, int] = {}
    for it in items:
        for name in it.get("topics") or []:
            name = (name or "").strip()
            if name:
                counts[name] = counts.get(name, 0) + 1
    return [
        {"topic": name, "count": n}
        for name, n in sorted(
            counts.items(), key=lambda kv: (-kv[1], kv[0])
        )
    ]


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order
