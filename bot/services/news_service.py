import logging
import re
import feedparser
import httpx
from dataclasses import dataclass
from typing import Optional
from telegram import Bot
from telegram.constants import ParseMode
from bot.config import settings

logger = logging.getLogger(__name__)

GREETING = "☀️ Қайырлы таң!\n\nҚазіргі басты IT жаңалықтар:"

GLOBAL_SOURCE = {
    "name": "BBC World News",
    "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "emoji": "🌍",
}

RSS_SOURCES = [
    {
        "name": "Хабр — Лучшее за день",
        "url": "https://habr.com/ru/rss/best/daily/",
        "emoji": "🔥",
    },
    {
        "name": "Хабр — Программирование",
        "url": "https://habr.com/ru/rss/hub/programming/all/",
        "emoji": "💻",
    },
    {
        "name": "Хабр — Go",
        "url": "https://habr.com/ru/rss/hub/go/all/",
        "emoji": "🐹",
    },
]


@dataclass
class NewsItem:
    source: str
    emoji: str
    title: str
    link: str
    summary: str
    image_url: Optional[str] = None


def _clean_summary(text: Optional[str], max_len: int = 200) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = text.strip()
    if len(text) > max_len:
        text = text[:max_len].rsplit(" ", 1)[0] + "…"
    return text


def _extract_image(entry) -> Optional[str]:
    media = entry.get("media_content") or entry.get("media_thumbnail")
    if media:
        url = media[0].get("url")
        if url:
            return url
    for link in entry.get("links", []):
        if link.get("type", "").startswith("image/"):
            return link.get("href")
    html = entry.get("summary") or entry.get("description", "")
    if html:
        match = re.search(r'<img[^>]+src="([^"]+)"', html)
        if match:
            return match.group(1)
    return None


def _fetch_from_source(source: dict, count: int) -> list[NewsItem]:
    items: list[NewsItem] = []
    try:
        feed = feedparser.parse(source["url"])
        for entry in feed.entries[:count]:
            items.append(
                NewsItem(
                    source=source["name"],
                    emoji=source["emoji"],
                    title=entry.get("title", "No title"),
                    link=entry.get("link", ""),
                    summary=_clean_summary(
                        entry.get("summary") or entry.get("description", "")
                    ),
                    image_url=_extract_image(entry),
                )
            )
    except Exception as e:
        logger.warning(f"Failed to fetch RSS source {source['name']!r}: {e}")
    return items


async def fetch_global_news() -> list[NewsItem]:
    return _fetch_from_source(GLOBAL_SOURCE, count=1)


async def fetch_news(count_per_source: int = 1) -> list[NewsItem]:
    items: list[NewsItem] = []
    for source in RSS_SOURCES:
        items.extend(_fetch_from_source(source, count_per_source))
    return items


async def fetch_news_via_api(query: str = "programming technology") -> list[NewsItem]:
    if not settings.NEWS_API_KEY:
        return []
    url = "https://newsapi.org/v2/top-headlines"
    params = {
        "category": "technology",
        "language": "ru",
        "pageSize": 3,
        "apiKey": settings.NEWS_API_KEY,
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url, params=params)
            data = resp.json()
            items = []
            for article in data.get("articles", [])[:3]:
                items.append(
                    NewsItem(
                        source=article.get("source", {}).get("name", "News"),
                        emoji="📰",
                        title=article.get("title", ""),
                        link=article.get("url", ""),
                        summary=_clean_summary(article.get("description", "")),
                        image_url=article.get("urlToImage"),
                    )
                )
            return items
    except Exception as e:
        logger.warning(f"Failed to fetch news via NewsAPI: {e}")
        return []


async def get_morning_news() -> list[NewsItem]:
    global_news = await fetch_global_news()

    if settings.NEWS_API_KEY:
        it_news = await fetch_news_via_api()
        if not it_news:
            it_news = await fetch_news(count_per_source=1)
    else:
        it_news = await fetch_news(count_per_source=1)

    return global_news + it_news


def format_news_item_caption(item: NewsItem) -> str:
    lines = [f"{item.emoji} *{item.title}*", ""]
    if item.summary:
        lines.append(item.summary)
        lines.append("")
    lines.append(f"[Толығырақ оқу]({item.link})")
    return "\n".join(lines)


async def send_news_to_chat(bot: Bot, chat_id: int, news_items: list[NewsItem]) -> None:
    if not news_items:
        await bot.send_message(
            chat_id=chat_id,
            text="📭 Жаңалықтар әзірге қолжетімсіз. Кейінірек қайталап көр.",
        )
        return

    await bot.send_message(chat_id=chat_id, text=GREETING)

    for item in news_items:
        caption = format_news_item_caption(item)
        if item.image_url:
            try:
                await bot.send_photo(
                    chat_id=chat_id,
                    photo=item.image_url,
                    caption=caption,
                    parse_mode=ParseMode.MARKDOWN,
                )
                continue
            except Exception as e:
                logger.warning(f"Failed to send photo for {item.link!r}, falling back to text: {e}")
        await bot.send_message(
            chat_id=chat_id,
            text=caption,
            parse_mode=ParseMode.MARKDOWN,
            disable_web_page_preview=False,
        )
