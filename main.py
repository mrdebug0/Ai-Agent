import sys

from app.agents.aggregator_agent import AggregatorAgent
from app.config import DEFAULT_SCRAPE_HOURS
from app.database.create_tables import create_tables
from app.runner import run_scrapers
from app.services.email_digest import EmailDigestService


def main(hours: int = DEFAULT_SCRAPE_HOURS) -> None:
    print("=== 1. Ensuring Database Tables Exist ===")
    create_tables()

    print(f"\n=== 2. Running Scrapers (last {hours} hours) ===")
    scrape_results = run_scrapers(hours=hours)
    print(
        f"New items saved -> YouTube: {scrape_results['youtube_added']}, "
        f"OpenAI: {scrape_results['openai_added']}, "
        f"Anthropic: {scrape_results['anthropic_added']}"
    )

    print("\n=== 3. Generating AI News Digest ===")
    agent = AggregatorAgent()
    digest = agent.generate_digest(hours=hours)
    print(f"Saved digest #{digest.id}: {digest.headline}")

    print("\n=== 4. Sending Email Digest ===")
    emailer = EmailDigestService()
    sent = emailer.send_digest(
        subject=f"AI News Digest: {digest.headline}",
        markdown_content=digest.markdown_content,
    )
    if not sent:
        print("\n--- Digest Preview ---")
        print(digest.markdown_content[:1000])


if __name__ == "__main__":
    hours_arg = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SCRAPE_HOURS
    main(hours=hours_arg)
