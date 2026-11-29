# pcwelt-mcp 💻

mcp-name: io.github.mohammad-abbasi-sh/pcwelt-mcp

سرور MCP غیررسمی و **فقط‌خواندنی** برای **[PC-WELT](https://www.pcwelt.de)** — یکی از بزرگ‌ترین مجله‌های فناوری آلمان (IDG) — از طریق فید رسمی RSS وردپرس (‎/feed/‎ با ۲۰ مورد) و صفحات مقاله که متن کامل آن‌ها در بلوک JSON-LD ‏`Article`‏ (`articleBody`) است (پاراگراف‌های `<article>` رندرشده در سرور، جایگزین آن هستند). تازه‌ترین اخبار فناوری، جست‌وجوی کلیدواژه، مقاله‌ها بر اساس موضوع، موضوع‌های فید امروز، تازه‌ترین دانلودهای نرم‌افزار (با اطلاعات نسخه) و متن کامل مقاله. بدون کلید، بدون ورود.

> ساختهٔ محمد عباسی، بخشی از «کارخانهٔ MCP آلمان». وابسته به PC-WELT نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی MCP Client اضافه کنید (stdio):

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

یا به‌صورت محلی اجرا کنید: `python -m pcwelt_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------|
| `pcwelt_latest` | تازه‌ترین اخبار فناوری PC-WELT (فید رسمی RSS، ۲۰ مورد)، از جدید به قدیم — `limit` ‏۱ تا ۲۰. هر مورد شامل عنوان، لینک مقاله، خلاصه (پاراگراف اول)، موضوع‌ها (برچسب‌های `<category>` فید)، بخش، آدرس تصویر و زمان انتشار است. موردهای دانلود `is_download: true` دارند، به‌علاوه نسخه، نوع نرم‌افزار، زبان و تاریخ به‌روزرسانی |
| `pcwelt_search_news` | جست‌وجوی اخبار PC-WELT با کلیدواژه (عنوان + خلاصه + موضوع‌ها) در فید رسمی RSS — `query` (مثلاً "Windows 11" یا "Black Friday")، `limit` ‏۱ تا ۲۰ |
| `pcwelt_by_topic` | تازه‌ترین مقاله‌های PC-WELT در یک موضوع — `topic`: ‏Laptops، Smart Home، Mobile، Graphics Cards، Personal Software، Computer Components، Smartphones و … (تطابق دقیق، بدون حساسیت به بزرگی و کوچکی حروف)؛ `limit` ‏۱ تا ۲۰ |
| `pcwelt_topics` | موضوع‌های فید اصلی امروز PC-WELT با تعداد مقاله‌های هر یک — از بیشترین به کمترین |
| `pcwelt_downloads` | تازه‌ترین دانلودهای نرم‌افزار PC-WELT (موردهای فید که توضیح آن‌ها جعبهٔ دانلود دارد)، از جدید به قدیم — `limit` ‏۱ تا ۲۰. هر مورد نام نرم‌افزار، نسخه (مثلاً "10.0 Build 3336")، تاریخ به‌روزرسانی، نوع نرم‌افزار (مثلاً "Shareware") و زبان را دارد، به‌علاوه لینک صفحهٔ دانلود |
| `pcwelt_get_article` | متن کامل یک صفحهٔ مقالهٔ PC-WELT (بلوک JSON-LD ‏`Article`‏ با `articleBody`؛ پاراگراف‌های `<article>` رندرشده در سرور جایگزین آن هستند) — `url`: آدرس مقاله در pcwelt.de (‎/article/<id>/<slug>.html‎). عنوان، نویسنده، زمان انتشار، بخش (از JSON-LD صفحه)، متن و تعداد کلمات را برمی‌گرداند. صفحهٔ PC-WELT Plus مقدار `paywalled: true` با فقط خلاصه به‌عنوان متن برمی‌گرداند — متن کامل نیازمند اشتراک است. صفحات دانلود `kind: "download"` با اطلاعات نسخه برمی‌گردانند. آدرس‌های فید، صفحهٔ اصلی و لینک‌های خارجی رد می‌شوند |
| `pcwelt_health` | بررسی دسترسی (ok / blocked / error) — یک درخواست مؤدبانه |

نمونهٔ خروجی (`pcwelt_latest` با `limit` برابر ۱):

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

نکته‌ها:
- سرور فید رسمی **RSS وردپرس** — `https://www.pcwelt.de/feed/` (۲۰ مورد، بررسی زنده در ۲۹ نوامبر ۲۰۲۶؛ ‎/feed/‎ با 301 به ‎/feed‎ canonical هدایت می‌شود و کلاینت آن را دنبال می‌کند) را می‌خواند. عنوان فید: "PC-WELT".
- **فید جداگانه برای هر بخش وجود ندارد:** ‎/news/feed‎، ‎/tests/feed‎ و ‎/ratgeber/feed‎ همه با 301 به همان فید اصلی هدایت می‌شوند (۲۰ مورد یکسان)؛ ‎/downloads/feed‎ به صفحهٔ فرود ‎/downloads‎ هدایت می‌شود، نه به یک فید — موضوع‌ها از برچسب‌های `<category>` فید می‌آیند، پس `pcwelt_by_topic` فید اصلی را در حافظه فیلتر می‌کند. هر عنصر `<category>` می‌تواند چند موضوع جدا شده با ویرگول داشته باشد ("Computer Components, Graphics Cards") و هر برچسب در XML دو بار تکرار شده است — موضوع‌ها با ویرگول جدا و یکتا می‌شوند (Laptops ‏۴، Personal Software ‏۴، Computer Components ‏۳، Smart Home ‏۳ و … — نمونه‌برداری ۲۹ نوامبر ۲۰۲۶).
- **توضیح فید، کل HTML مقاله است** (توضیح یک مورد خبری حدود ۹٬۹۰۰ کاراکتر بود) — خلاصهٔ برگردانده‌شده فقط پاراگراف اولِ غیرخالی است، نه کل HTML.
- فید **نویسنده ندارد** (بدون `dc:creator`) — نویسنده از JSON-LD صفحهٔ مقاله (نام `Person`، مثلاً "Dennis Steimels") می‌آید و فقط `pcwelt_get_article` آن را برمی‌گرداند. ابزار جداگانهٔ نویسنده وجود ندارد. هر ۲۰ مورد فید تصویر دارند (`<enclosure>`، آپلودهای wp-content).
- **دانلودها:** ۴ مورد از ۲۰ مورد فید دانلود نرم‌افزار هستند (توضیح آن‌ها یک div ‏`download_wrapper`‏ با Version / Update / Softwaretyp / Sprache دارد) — `pcwelt_downloads` آن‌ها را فیلتر می‌کند و اطلاعات نسخه را نشان می‌دهد (مثلاً SmartFTP نسخهٔ "10.0 Build 3336"، Shareware، آلمانی، به‌روزرسانی 29-11-2026).
- **متن مقاله، صادقانه:** صفحات PC-WELT یک بلوک JSON-LD ‏`Article`‏ با `articleBody` واقعی دارند (یک مقالهٔ خبری ۵۲۳ کلمه، یک صفحهٔ دانلود ۲۵۷ کلمه) به‌علاوه یک بلوک `NewsArticle` که بخش (`articleSection`، مثلاً "Graphics Cards") را دارد اما متن ندارد. پاراگراف‌های `<article>` جایگزین هستند؛ پاراگراف اول یک افشای وابستگی («Wenn Sie über Links in unseren Artikeln einkaufen … erhalten wir eine kleine Provision») است و فیلتر می‌شود. برچسب `<title>` عنوان ساده را دارد.
- **پی‌وال، صادقانه (احتیاطی، تأییدنشده):** در هیچ‌یک از دو مقالهٔ نمونه‌برداری‌شده نشانی از «PC-WELT Plus» نبود (هر دو رایگان بودند) و فید هم پرچم پریمیوم ندارد — ۳ مورد «Plus» در فید نام محصول هستند («Logitech Plus Tastatur»، «Fire TV-Soundbar Plus»)، پس هیچ مقالهٔ پولی‌ای قابل نمونه‌برداری نبود. اگر صفحه‌ای نشان Plus / مخصوص اعضا داشته باشد و `articleBody` در JSON-LD آن خالی باشد و متن `<article>` آن پس از فیلتر خالی باشد، `pcwelt_get_article` مقدار `paywalled: true` با فقط خلاصه به‌عنوان متن برمی‌گرداند — هرگز متن ساختگی. این شاخه پیاده شده و با یک فیکسچر مصنوعی تست شده است.
- داده‌ها: فید عمومی RSS و صفحات مقالهٔ PC-WELT — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — آفلاین، فید واقعی ضبط‌شده (۲۰ مورد) و دو صفحهٔ مقالهٔ واقعی (یک مقالهٔ خبری و یک صفحهٔ دانلود) را تجزیه می‌کند؛ شاخهٔ پی‌وال از یک صفحهٔ مصنوعی کوچک استفاده می‌کند
- `tests/test_live.py` — درخواست‌های زندهٔ محتاطانه به pcwelt.de

تست‌ها: ۳۲ از ۳۲ سبز (۲۵ آفلاین + ۷ زنده، ۲۹ نوامبر ۲۰۲۶).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — رایگان برای استفادهٔ شخصی و غیرتجاری؛ استفادهٔ تجاری نیازمند مجوز جداگانه است (به LICENSE مراجعه کنید).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
