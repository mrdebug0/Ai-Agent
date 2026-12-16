from datetime import datetime, timedelta, timezone
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import AnthropicArticle, NewsDigest, OpenAIArticle, YouTubeVideo
from app.scrapers.anthropic import AnthropicArticle as AnthropicArticleSchema
from app.scrapers.openai_news import OpenAIArticle as OpenAIArticleSchema
from app.scrapers.youtube import ChannelVideo as ChannelVideoSchema


class NewsRepository:
    """Handles duplicate-safe persistence and queries for scraped AI news."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def bulk_create_youtube_videos(
        self, videos: Iterable[ChannelVideoSchema], channel_id: str
    ) -> int:
        video_list = list(videos)
        if not video_list:
            return 0

        existing_ids = set(
            self.session.scalars(
                select(YouTubeVideo.video_id).where(
                    YouTubeVideo.video_id.in_([v.video_id for v in video_list])
                )
            )
        )

        new_rows = [
            YouTubeVideo(
                video_id=v.video_id,
                title=v.title,
                url=v.url,
                channel_id=channel_id,
                published_at=v.published_at,
                description=v.description,
                transcript=v.transcript,
            )
            for v in video_list
            if v.video_id not in existing_ids
        ]
        self.session.add_all(new_rows)
        return len(new_rows)

    def bulk_create_openai_articles(
        self, articles: Iterable[OpenAIArticleSchema]
    ) -> int:
        article_list = list(articles)
        if not article_list:
            return 0

        existing_guids = set(
            self.session.scalars(
                select(OpenAIArticle.guid).where(
                    OpenAIArticle.guid.in_([a.guid for a in article_list])
                )
            )
        )

        new_rows = [
            OpenAIArticle(
                guid=a.guid,
                title=a.title,
                url=a.url,
                published_at=a.published_at,
                description=a.description,
                category=a.category,
            )
            for a in article_list
            if a.guid not in existing_guids
        ]
        self.session.add_all(new_rows)
        return len(new_rows)

    def bulk_create_anthropic_articles(
        self, articles: Iterable[AnthropicArticleSchema]
    ) -> int:
        article_list = list(articles)
        if not article_list:
            return 0

        existing_guids = set(
            self.session.scalars(
                select(AnthropicArticle.guid).where(
                    AnthropicArticle.guid.in_([a.guid for a in article_list])
                )
            )
        )

        new_rows = [
            AnthropicArticle(
                guid=a.guid,
                title=a.title,
                url=a.url,
                published_at=a.published_at,
                description=a.description,
                category=a.category,
                markdown=a.markdown,
            )
            for a in article_list
            if a.guid not in existing_guids
        ]
        self.session.add_all(new_rows)
        return len(new_rows)

    def get_recent_youtube_videos(self, hours: int = 24) -> list[YouTubeVideo]:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        return list(
            self.session.scalars(
                select(YouTubeVideo)
                .where(YouTubeVideo.published_at >= cutoff)
                .order_by(YouTubeVideo.published_at.desc())
            )
        )

    def get_recent_openai_articles(self, hours: int = 24) -> list[OpenAIArticle]:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        return list(
            self.session.scalars(
                select(OpenAIArticle)
                .where(OpenAIArticle.published_at >= cutoff)
                .order_by(OpenAIArticle.published_at.desc())
            )
        )

    def get_recent_anthropic_articles(self, hours: int = 24) -> list[AnthropicArticle]:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        return list(
            self.session.scalars(
                select(AnthropicArticle)
                .where(AnthropicArticle.published_at >= cutoff)
                .order_by(AnthropicArticle.published_at.desc())
            )
        )
