from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import parse_qs, urlparse

import feedparser
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi


class Transcript(BaseModel):
    """Transcript text extracted from a YouTube video."""

    text: str


class ChannelVideo(BaseModel):
    """Metadata and optional transcript for a YouTube channel video."""

    title: str
    url: str
    video_id: str
    published_at: datetime
    description: str = ""
    transcript: Optional[str] = None


class YouTubeScraper:
    """Scrapes recent videos from YouTube channel RSS feeds and fetches transcripts."""

    def __init__(self) -> None:
        self._transcript_api = YouTubeTranscriptApi()

    @staticmethod
    def _get_rss_url(channel_id: str) -> str:
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

    @staticmethod
    def _extract_video_id(entry: dict) -> str:
        if entry.get("yt_videoid"):
            return str(entry["yt_videoid"])
        link = entry.get("link", "")
        parsed = urlparse(link)
        query_id = parse_qs(parsed.query).get("v")
        if query_id:
            return query_id[0]
        return parsed.path.rstrip("/").split("/")[-1]

    def get_transcript(self, video_id: str) -> Optional[Transcript]:
        """Fetch and join the transcript for a YouTube video ID."""
        try:
            fetched = self._transcript_api.fetch(video_id)
            text = " ".join(snippet.text for snippet in fetched)
            return Transcript(text=text)
        except Exception as exc:
            print(f"Could not fetch transcript for {video_id}: {exc}")
            return None

    def get_latest_videos(
        self, channel_id: str, hours: int = 24
    ) -> list[ChannelVideo]:
        """Return videos published within the last `hours` for a channel ID."""
        feed = feedparser.parse(self._get_rss_url(channel_id))
        if not feed.entries:
            return []

        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        videos: list[ChannelVideo] = []

        for entry in feed.entries:
            published_struct = entry.get("published_parsed")
            if not published_struct:
                continue

            published_at = datetime(*published_struct[:6], tzinfo=timezone.utc)
            if published_at < cutoff_time:
                continue

            video_id = self._extract_video_id(entry)
            videos.append(
                ChannelVideo(
                    title=entry.get("title", ""),
                    url=entry.get("link", ""),
                    video_id=video_id,
                    published_at=published_at,
                    description=entry.get("summary", ""),
                )
            )

        return videos

    def scrape_channel(
        self, channel_id: str, hours: int = 24
    ) -> list[ChannelVideo]:
        """Fetch recent videos for a channel and populate their transcripts."""
        videos = self.get_latest_videos(channel_id=channel_id, hours=hours)
        for video in videos:
            transcript = self.get_transcript(video.video_id)
            if transcript:
                video.transcript = transcript.text
        return videos


if __name__ == "__main__":
    scraper = YouTubeScraper()
    # Test transcript fetch using the tutorial video ID
    sample_transcript = scraper.get_transcript("E8zpgNPx8jE")
    if sample_transcript:
        print(f"Transcript length: {len(sample_transcript.text)} chars")
        print(sample_transcript.text[:300] + "...")
