import feedparser
import httpx
from dataclasses import dataclass
from typing import Optional
from bot.config import settings

RSS_SOURCES = [
    {
        "name": "Hacker News",
        "url": "https://hnrss.org/frontpage?count=5",
        "emoji": "🟠",
    },
    {
        "name": "Dev.to",
        "url": "https://dev.to/feed/tag/programming",
        "emoji": "💻",
    },
    {
        "name": "TechCrunch",
        "url": "https://techcrunch.com/feed/",
        "emoji": "🚀",
    },
    {
        "name": "The Verge Tech",
        "url": "https://www.theverge.com/rss/index.xml",
        "emoji": "📱",
    },
    {
        "name": "Go Blog",
        "url": "https://go.dev/blog/feed.atom",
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


def _clean_summary(text: Optional[str], max_len: int = 200) -> str:
    if not text:
        return ""
    import re
    text = re.sub(r"<[^>]+>", "", text)
    text = text.strip()
    if len(text) > max_len:
        text = text[:max_len].rsplit(" ", 1)[0] + "…"
    return text


async def fetch_news(count_per_source: int = 1) -> list[NewsItem]:
    items: list[NewsItem] = []
    for source in RSS_SOURCES[:3]:
        try:
            feed = feedparser.parse(source["url"])
            entries = feed.entries[:count_per_source]
            for entry in entries:
                items.append(
                    NewsItem(
                        source=source["name"],
                        emoji=source["emoji"],
                        title=entry.get("title", "No title"),
                        link=entry.get("link", ""),
                        summary=_clean_summary(
                            entry.get("summary") or entry.get("description", "")
                        ),
                    )
                )
        except Exception:
            continue
    return items


async def fetch_news_via_api(query: str = "programming technology") -> list[NewsItem]:
    if not settings.NEWS_API_KEY:
        return []
    url = "https://newsapi.org/v2/top-headlines"
    params = {
        "category": "technology",
        "language": "en",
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
                    )
                )
            return items
    except Exception:
        return []


async def get_morning_news() -> list[NewsItem]:
    if settings.NEWS_API_KEY:
        news = await fetch_news_via_api()
        if news:
            return news
    return await fetch_news(count_per_source=1)


def format_news_message(news_items: list[NewsItem]) -> str:
    if not news_items:
        return "📭 Новости временно недоступны. Попробуй позже."

    lines = ["☀️ *Доброе утро! Вот твои новости на сегодня:*\n"]
    for i, item in enumerate(news_items, 1):
        lines.append(f"{item.emoji} *{item.source}*")
        lines.append(f"📌 [{item.title}]({item.link})")
        if item.summary:
            lines.append(f"_{item.summary}_")
        lines.append("")

    lines.append("━━━━━━━━━━━━━━")
    lines.append("Хорошего дня и продуктивного кода! 💪")
    return "\n".join(lines)
