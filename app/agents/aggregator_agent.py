from app.config import DEFAULT_SCRAPE_HOURS
from app.database.db import get_session
from app.database.models import NewsDigest
from app.database.repository import NewsRepository
from app.services.summarizer import DailyDigest, SummarizerService


class AggregatorAgent:
    """Orchestrates loading recent news from Postgres and generating a digest."""

    def __init__(self, model: str = "gemini-3.5-flash-lite") -> None:
        self.summarizer = SummarizerService(model=model)

    @staticmethod
    def _format_digest_markdown(digest: DailyDigest) -> str:
        lines = [
            f"# {digest.headline}",
            "",
            digest.intro,
            "",
            "---",
            "",
        ]
        for idx, story in enumerate(digest.top_stories, start=1):
            lines.append(
                f"### {idx}. [{story.title}]({story.url}) "
                f"({story.source} | Score: {story.relevance_score}/10)"
            )
            lines.append(story.summary)
            lines.append("")
            for bullet in story.key_takeaways:
                lines.append(f"- {bullet}")
            lines.append("")
        return "\n".join(lines)

    def generate_digest(self, hours: int = DEFAULT_SCRAPE_HOURS) -> NewsDigest:
        """Load recent items from Postgres, curate with Gemini, and save digest."""
        with get_session() as session:
            repo = NewsRepository(session)
            yt_videos = repo.get_recent_youtube_videos(hours=hours)
            oa_articles = repo.get_recent_openai_articles(hours=hours)
            anth_articles = repo.get_recent_anthropic_articles(hours=hours)

            total_items = len(yt_videos) + len(oa_articles) + len(anth_articles)
            if total_items == 0:
                raise RuntimeError(
                    f"No scraped items found in the last {hours} hours. "
                    "Run `python -m app.runner` first."
                )

            sections: list[str] = []
            for v in yt_videos[:8]:
                content = (v.transcript or v.description)[:1200]
                sections.append(
                    f"[YouTube] {v.title}\nURL: {v.url}\nContent: {content}"
                )
            for a in oa_articles[:8]:
                sections.append(
                    f"[OpenAI] {a.title}\nURL: {a.url}\nDescription: {a.description[:1000]}"
                )
            for a in anth_articles[:8]:
                content = (a.markdown or a.description)[:1200]
                sections.append(
                    f"[Anthropic] {a.title}\nURL: {a.url}\nContent: {content}"
                )

            raw_text = "\n\n---\n\n".join(sections)
            digest = self.summarizer.curate_digest(raw_text)
            markdown = self._format_digest_markdown(digest)

            db_digest = NewsDigest(
                headline=digest.headline,
                markdown_content=markdown,
                item_count=len(digest.top_stories),
            )
            session.add(db_digest)
            session.flush()
            session.refresh(db_digest)
            return db_digest


if __name__ == "__main__":
    agent = AggregatorAgent()
    result = agent.generate_digest()
    print(f"Saved digest #{result.id}: {result.headline}\n")
    print(result.markdown_content[:800])
