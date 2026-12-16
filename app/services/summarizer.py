import os
from typing import Optional

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field

load_dotenv()


class DigestItem(BaseModel):
    """A single summarized and ranked AI news story."""

    source: str = Field(description="Source name: YouTube, OpenAI, or Anthropic")
    title: str
    url: str
    summary: str = Field(description="Concise 2-3 sentence summary of why this matters")
    key_takeaways: list[str] = Field(description="2-3 bullet-point takeaways")
    relevance_score: int = Field(
        ge=1, le=10, description="Importance score from 1 (low) to 10 (must-read)"
    )


class DailyDigest(BaseModel):
    """Curated daily AI news digest produced by the LLM."""

    headline: str = Field(description="Catchy overall headline for today's AI news")
    intro: str = Field(description="2-sentence executive overview of today's trends")
    top_stories: list[DigestItem] = Field(
        description="Stories ranked from highest relevance_score to lowest"
    )


class SummarizerService:
    """Uses Gemini (google-genai) to summarize and rank scraped AI news."""

    def __init__(self, model: str = "gemini-3.5-flash-lite") -> None:
        api_key: Optional[str] = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "Missing GEMINI_API_KEY (or GOOGLE_API_KEY) in .env. "
                "Add your Gemini API key to .env to run the summarizer."
            )
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def curate_digest(self, raw_items_text: str) -> DailyDigest:
        """Summarize and rank raw scraped items into a structured DailyDigest."""
        prompt = (
            "You are an expert AI news editor. Review the following recently scraped "
            "AI news articles and YouTube video transcripts. Select and rank the top 8-10 most "
            "important stories, write crisp 2-3 sentence summaries, and extract 2-3 "
            "actionable key takeaways for each.\n\n"
            f"{raw_items_text}"
        )

        models_to_try = [self.model]
        if self.model != "gemini-4-hydrogen":
            models_to_try.append("gemini-4-hydrogen")

        last_err: Optional[Exception] = None
        for model_name in models_to_try:
            try:
                interaction = self.client.interactions.create(
                    model=model_name,
                    input=prompt,
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": DailyDigest.model_json_schema(),
                    },
                )
                return DailyDigest.model_validate_json(interaction.output_text)
            except Exception as exc:
                last_err = exc
                print(f"Model {model_name} failed ({exc}), trying next fallback...")

        raise RuntimeError(f"All models failed: {last_err}") from last_err
