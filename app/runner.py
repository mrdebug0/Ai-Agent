from app.config import DEFAULT_SCRAPE_HOURS, YOUTUBE_CHANNELS
from app.database.db import get_session
from app.database.repository import NewsRepository
from app.scrapers.anthropic import AnthropicScraper
from app.scrapers.openai_news import OpenAIScraper
from app.scrapers.youtube import YouTubeScraper


def run_scrapers(hours: int = DEFAULT_SCRAPE_HOURS) -> dict[str, int]:
    """Run all scrapers and persist newly discovered items to PostgreSQL."""
    yt_scraper = YouTubeScraper()
    oa_scraper = OpenAIScraper()
    anth_scraper = AnthropicScraper()

    openai_articles = oa_scraper.get_articles(hours=hours)
    anthropic_articles = anth_scraper.scrape_articles(hours=hours)

    youtube_added = 0
    with get_session() as session:
        repo = NewsRepository(session)

        for channel_id in YOUTUBE_CHANNELS:
            videos = yt_scraper.scrape_channel(channel_id=channel_id, hours=hours)
            youtube_added += repo.bulk_create_youtube_videos(videos, channel_id=channel_id)

        openai_added = repo.bulk_create_openai_articles(openai_articles)
        anthropic_added = repo.bulk_create_anthropic_articles(anthropic_articles)

    results = {
        "youtube_added": youtube_added,
        "openai_added": openai_added,
        "anthropic_added": anthropic_added,
    }
    print(
        f"Scrape complete -> YouTube: +{youtube_added}, "
        f"OpenAI: +{openai_added}, Anthropic: +{anthropic_added}"
    )
    return results


if __name__ == "__main__":
    run_scrapers()
