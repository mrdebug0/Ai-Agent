from datetime import datetime, timedelta, timezone
from typing import Optional

import feedparser
from pydantic import BaseModel


class OpenAIArticle(BaseModel):
    """Metadata for an OpenAI news article from the RSS feed."""

    title: str
    url: str
    guid: str
    published_at: datetime
    description: str = ""
    category: Optional[str] = None


class OpenAIScraper:
    """Scrapes recent OpenAI news articles via the official RSS feed."""

    RSS_URL = "https://openai.com/news/rss.xml"

    def get_articles(self, hours: int = 24) -> list[OpenAIArticle]:
        """Return OpenAI articles published within the last `hours`."""
        feed = feedparser.parse(self.RSS_URL)
        if not feed.entries:
            return []

        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        articles: list[OpenAIArticle] = []

        for entry in feed.entries:
            published_struct = entry.get("published_parsed")
            if not published_struct:
                continue

            published_at = datetime(*published_struct[:6], tzinfo=timezone.utc)
            if published_at < cutoff_time:
                continue

            tags = entry.get("tags") or []
            category = tags[0].get("term") if tags else None

            articles.append(
                OpenAIArticle(
                    title=entry.get("title", ""),
                    url=entry.get("link", ""),
                    guid=entry.get("id", entry.get("link", "")),
                    published_at=published_at,
                    description=entry.get("summary", ""),
                    category=category,
                )
            )

        return articles


if __name__ == "__main__":
    scraper = OpenAIScraper()
    recent = scraper.get_articles(hours=24 * 14)
    print(f"Found {len(recent)} OpenAI articles in the last 14 days")
    for article in recent[:5]:
        print(f"- [{article.published_at.date()}] {article.title} -> {article.url}")
