from datetime import datetime, timedelta, timezone
from typing import Optional

import feedparser
import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel


class AnthropicArticle(BaseModel):
    """Metadata and optional content for an Anthropic article."""

    title: str
    url: str
    guid: str
    published_at: datetime
    description: str = ""
    category: Optional[str] = None
    markdown: Optional[str] = None


class AnthropicScraper:
    """Scrapes recent Anthropic news, engineering, and research posts."""

    FEED_URLS = [
        "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml",
        "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_engineering.xml",
        "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_research.xml",
    ]

    def get_articles(self, hours: int = 24) -> list[AnthropicArticle]:
        """Return Anthropic articles published within the last `hours` across all feeds."""
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        articles: list[AnthropicArticle] = []
        seen_urls: set[str] = set()

        for feed_url in self.FEED_URLS:
            feed = feedparser.parse(feed_url)
            if not feed.entries:
                continue

            for entry in feed.entries:
                published_struct = entry.get("published_parsed")
                if not published_struct:
                    continue

                published_at = datetime(*published_struct[:6], tzinfo=timezone.utc)
                if published_at < cutoff_time:
                    continue

                url = entry.get("link", "")
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)

                tags = entry.get("tags") or []
                category = tags[0].get("term") if tags else None

                articles.append(
                    AnthropicArticle(
                        title=entry.get("title", ""),
                        url=url,
                        guid=entry.get("id", url),
                        published_at=published_at,
                        description=entry.get("summary", ""),
                        category=category,
                    )
                )

        articles.sort(key=lambda a: a.published_at, reverse=True)
        return articles

    def url_to_markdown(self, url: str) -> Optional[str]:
        """Fetch an Anthropic article URL and extract clean text/markdown."""
        try:
            # Prefer docling if installed (as used in the tutorial), otherwise fallback to httpx + bs4
            try:
                from docling.document_converter import DocumentConverter

                result = DocumentConverter().convert(url)
                return result.document.export_to_markdown()
            except ImportError:
                pass

            resp = httpx.get(url, follow_redirects=True, timeout=15.0)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            main = soup.find("main") or soup.find("article") or soup.body
            if not main:
                return None
            lines = [line.strip() for line in main.get_text("\n").splitlines() if line.strip()]
            return "\n\n".join(lines)
        except Exception as exc:
            print(f"Could not scrape {url}: {exc}")
            return None

    def scrape_articles(self, hours: int = 24) -> list[AnthropicArticle]:
        """Fetch recent Anthropic articles and populate their markdown content."""
        articles = self.get_articles(hours=hours)
        for article in articles:
            article.markdown = self.url_to_markdown(article.url)
        return articles


if __name__ == "__main__":
    scraper = AnthropicScraper()
    recent = scraper.get_articles(hours=24 * 30)
    print(f"Found {len(recent)} Anthropic articles in the last 30 days")
    for article in recent[:5]:
        print(f"- [{article.published_at.date()}] {article.title} -> {article.url}")
    if recent:
        md = scraper.url_to_markdown(recent[0].url)
        if md:
            print(f"\nFirst article preview ({len(md)} chars):\n{md[:300]}...")
