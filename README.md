# AI News Aggregator

An end-to-end GenAI pipeline that automatically monitors AI YouTube channels, OpenAI News, and Anthropic Research/Engineering blogs, stores deduplicated content in PostgreSQL, curates and ranks the top stories with Gemini structured outputs, and delivers a polished HTML newsletter digest to your inbox.

## Architecture

1. **Scrapers (`app/scrapers/`)**
   - `youtube.py`: Fetches recent uploads via YouTube XML RSS feeds (`feedparser`) and extracts transcripts (`youtube-transcript-api`).
   - `openai_news.py`: Parses OpenAI's official news RSS feed.
   - `anthropic.py`: Aggregates Anthropic's News, Engineering, and Research XML feeds and extracts full article content (`docling` / `BeautifulSoup`).
2. **Database Layer (`app/database/` & `docker/`)**
   - `docker/docker-compose.yml`: Runs PostgreSQL 17 locally in Docker.
   - `models.py`, `db.py`, `repository.py`: SQLAlchemy 2.0 ORM models with duplicate-safe bulk inserts and digest persistence.
3. **AI Curation (`app/services/summarizer.py` & `app/agents/aggregator_agent.py`)**
   - Uses `google-genai` (`gemini-3.5-flash-lite` with `gemini-4-hydrogen` fallback) and Pydantic JSON schemas (`DailyDigest`) to rank stories 1–10 and extract key takeaways.
4. **Newsletter Delivery (`app/services/email_digest.py`)**
   - Renders the Markdown digest into a modern responsive HTML email newsletter and delivers it via Resend (HTTPS API) or SMTP.

## Quick Start

```powershell
# 1. Start PostgreSQL
docker compose -f docker/docker-compose.yml up -d

# 2. Configure environment variables
cp .env.example .env  # Add GEMINI_API_KEY, RESEND_API_KEY, EMAIL_TO

# 3. Install dependencies
uv pip install -r requirements.txt

# 4. Run the full pipeline (default: last 7 days, or pass hours e.g. 24)
.\.venv\Scripts\python.exe main.py 24
```
