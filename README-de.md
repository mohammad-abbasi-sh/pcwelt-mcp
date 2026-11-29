# pcwelt-mcp 💻

mcp-name: io.github.mohammad-abbasi-sh/pcwelt-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[PC-WELT](https://www.pcwelt.de)** — eines der größten deutschen Tech-Magazine (IDG) — über den offiziellen WordPress-RSS-Feed (/feed/, 20 Einträge) und Artikelseiten, deren Volltext im JSON-LD-`Article`-Block (`articleBody`) steht (die serverseitig gerenderten `<article>`-Absätze sind der Fallback). Neueste Tech-Meldungen, Stichwortsuche, Artikel nach Thema, die Themen des heutigen Feeds, die neuesten Software-Downloads (mit Versionsangaben) und Volltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi als Teil der „Germany MCP factory". Nicht mit PC-WELT verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

```json
{
  "mcpServers": {
    "pcwelt": {
      "command": "uvx",
      "args": ["pcwelt-mcp==0.1.0"]
    }
  }
}
```

Oder lokal starten: `python -m pcwelt_mcp.server` (benötigt `mcp<2`, `httpx`).

## Tools

| Tool | Beschreibung |
|------|-------------|
| `pcwelt_latest` | Neueste PC-WELT-Tech-Meldungen (der offizielle Haupt-RSS-Feed, 20 Einträge), neueste zuerst — `limit` 1..20. Jeder Eintrag enthält Titel, Artikellink, Teaser (der erste Absatz), Themen (die `<category>`-Tags des Feeds), Ressort, Bild-URL und Veröffentlichungszeit. Download-Einträge tragen `is_download: true` sowie Version, Softwaretyp, Sprache und Updatedatum |
| `pcwelt_search_news` | Stichwortsuche in den PC-WELT-Meldungen (Titel + Teaser + Themen) im offiziellen Haupt-RSS-Feed — `query` (z. B. „Windows 11" oder „Black Friday"), `limit` 1..20 |
| `pcwelt_by_topic` | Neueste PC-WELT-Artikel zu einem Thema — `topic`: Laptops, Smart Home, Mobile, Graphics Cards, Personal Software, Computer Components, Smartphones, … (exakte Übereinstimmung, Groß-/Kleinschreibung egal); `limit` 1..20 |
| `pcwelt_topics` | Die Themen des heutigen PC-WELT-Hauptfeeds mit der Zahl der Artikel je Thema — die meisten Artikel zuerst |
| `pcwelt_downloads` | Neueste Software-Downloads von PC-WELT (die Feed-Einträge, deren Beschreibung eine Downloadbox trägt), neueste zuerst — `limit` 1..20. Jeder Eintrag enthält Softwarename, Version (z. B. „10.0 Build 3336"), Updatedatum, Softwaretyp (z. B. „Shareware") und Sprache sowie den Link zur Downloadseite |
| `pcwelt_get_article` | Volltext einer PC-WELT-Artikelseite (der JSON-LD-`Article`-Block `articleBody`; die serverseitig gerenderten `<article>`-Absätze sind der Fallback) — `url`: eine pcwelt.de-Artikel-URL (/article/<id>/<slug>.html). Liefert Titel, Autor:in, Veröffentlichungszeit, Ressort (aus dem JSON-LD der Seite), Text und Wortzahl. Eine PC-WELT-Plus-Seite liefert `paywalled: true` mit nur dem Teaser als Text — der Volltext braucht ein Abonnement. Downloadseiten liefern `kind: "download"` mit den Versionsangaben. Feed-URLs, die Startseite und externe Links werden abgelehnt |
| `pcwelt_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Beispielausgabe (`pcwelt_latest`, `limit` 1):

```json
{"feed_title": "PC-WELT", "total_results": 20, "count": 1,
 "items": [
  {"title": "Gewinne bis morgen eine limitierte ZOTAC GeForce RTX 5080 im Wert von rund 2.500 Euro",
   "link": "https://www.pcwelt.de/article/3281698/zotac-geforce-rtx-5080-20th-anniversary-edition-gewinnspiel-black-friday-aktion-letzte-chance.html",
   "description": "Morgen endet die Black-Friday-Woche mit dem Cyber Monday! Bei PC-WELT dreht sich deshalb alles um attraktive Technik-Angebote und möglichst große Ersparnisse.",
   "published": "2026-11-29T09:22:25+00:00",
   "topics": ["Computer Components", "Graphics Cards"], "topic": "Computer Components",
   "section": "Computer Components", "is_download": false,
   "image_url": "https://www.pcwelt.de/wp-content/uploads/2026/11/3281698-0-63475000-1794561473-Zotac-GeForce-RTX-5080.jpg?quality=50&strip=all"},
  ...]}
```

Hinweise:
- Der Server liest den offiziellen **WordPress-RSS-Feed** — `https://www.pcwelt.de/feed/` (20 Einträge, live verifiziert am 2026-11-29; /feed/ leitet per 301 auf den kanonischen /feed weiter, dem der Client folgt). Feed-Titel: „PC-WELT".
- **Keine Themen-Feeds:** /news/feed, /tests/feed und /ratgeber/feed leiten alle per 301 auf denselben Hauptfeed weiter (20 identische Einträge); /downloads/feed leitet auf die /downloads-Landingpage weiter, nicht auf einen Feed — die Themen stammen aus den `<category>`-Tags des Feeds, daher filtert `pcwelt_by_topic` den Hauptfeed im Speicher. Jedes `<category>`-Element kann mehrere kommagetrennte Themen enthalten („Computer Components, Graphics Cards") und jedes Tag ist im XML doppelt vorhanden — die Themen werden an Kommas getrennt und dedupliziert (Laptops 4, Personal Software 4, Computer Components 3, Smart Home 3, … — Stichprobe vom 2026-11-29).
- **Die Feed-Beschreibung ist das VOLLSTÄNDIGE Artikel-HTML** (die Beschreibung eines Nachrichteneintrags war ~9.900 Zeichen lang) — als Teaser wird nur der erste nicht-leere Absatz zurückgegeben, niemals das ganze HTML.
- Der Feed nennt **keine Autor:innen** (kein `dc:creator`) — die Autorin / der Autor stammt aus dem JSON-LD der Artikelseite (`Person`-Name, z. B. „Dennis Steimels") und wird nur von `pcwelt_get_article` geliefert. Es gibt kein Autor:innen-Tool. Alle 20 Feed-Einträge tragen ein Bild (`<enclosure>`, wp-content-Uploads).
- **Downloads:** 4 der 20 Feed-Einträge sind Software-Downloads (ihre Beschreibung trägt ein `download_wrapper`-Div mit Version / Update / Softwaretyp / Sprache) — `pcwelt_downloads` filtert diese und liefert die Versionsangaben (z. B. SmartFTP „10.0 Build 3336", Shareware, Deutsch, aktualisiert 29-11-2026).
- **Artikeltext, ehrlich:** PC-WELT-Seiten tragen einen JSON-LD-`Article`-Block mit einem echten `articleBody` (ein Nachrichtenartikel: 523 Wörter, eine Downloadseite: 257 Wörter) plus einen `NewsArticle`-Block, der das Ressort (`articleSection`, z. B. „Graphics Cards") trägt, aber keinen Text. Die `<article>`-Absätze sind der Fallback; der erste ist ein Affiliate-Hinweis („Wenn Sie über Links in unseren Artikeln einkaufen … erhalten wir eine kleine Provision") und wird herausgefiltert. Das `<title>`-Tag trägt die einfache Überschrift.
- **Paywall, ehrlich (defensiv, nicht verifiziert):** Auf keinem der beiden untersuchten Artikel erschien ein „PC-WELT Plus"-Hinweis (beide frei), und der Feed trägt kein Premium-Kennzeichen — die 3 „Plus"-Treffer im Feed sind Produktnamen („Logitech Plus Tastatur", „Fire TV-Soundbar Plus"), daher konnte kein Bezahlartikel untersucht werden. Trägt eine Seite eine Plus-/Mitglieder-Markierung UND ist ihr JSON-LD-`articleBody` leer UND ihr `<article>`-Text nach der Filterung leer, liefert `pcwelt_get_article` `paywalled: true` mit nur dem Teaser als Text — niemals erfundenen Text. Der Zweig ist implementiert und mit einer synthetischen Testseite abgedeckt.
- Daten: öffentlicher RSS-Feed und Artikelseiten von PC-WELT — kein Schlüssel, kein Login, nur lesend.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst den echten aufgezeichneten Feed (20 Einträge) sowie zwei echte Artikelseiten (einen Nachrichtenartikel und eine Downloadseite); der Paywall-Zweig nutzt eine kleine synthetische Seite
- `tests/test_live.py` — vorsichtige Live-Anfragen an pcwelt.de

Tests: 32/32 grün (25 offline + 7 live, 2026-11-29).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für persönliche und nicht-kommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
