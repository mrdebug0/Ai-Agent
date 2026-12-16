import html
import os
import re
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage

import httpx
from dotenv import load_dotenv

load_dotenv()


class EmailDigestService:
    """Sends the generated Markdown AI news digest via Resend (HTTPS) or SMTP."""

    def __init__(self) -> None:
        self.resend_api_key = os.getenv("RESEND_API_KEY", "")
        self.resend_from = os.getenv(
            "RESEND_FROM", "AI News Aggregator <onboarding@resend.dev>"
        )
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.email_to = os.getenv("EMAIL_TO", "") or self.smtp_user

    def is_configured(self) -> bool:
        has_resend = bool(self.resend_api_key and self.email_to)
        has_smtp = bool(self.smtp_user and self.smtp_password and self.email_to)
        return has_resend or has_smtp

    @staticmethod
    def _badge_style(source: str) -> str:
        s = source.lower()
        if "openai" in s:
            return "background:#ecfdf5;color:#065f46;border:1px solid #a7f3d0;"
        if "anthropic" in s:
            return "background:#fff7ed;color:#9a3412;border:1px solid #fed7aa;"
        if "youtube" in s:
            return "background:#fef2f2;color:#991b1b;border:1px solid #fecaca;"
        return "background:#eff6ff;color:#1e40af;border:1px solid #bfdbfe;"

    @classmethod
    def _markdown_to_html(cls, md_text: str) -> str:
        """Convert digest Markdown into a modern, newsletter-style HTML email."""
        lines = md_text.splitlines()
        today_str = datetime.now(timezone.utc).strftime("%B %d, %Y")

        headline = "AI News Digest"
        intro_lines: list[str] = []
        stories: list[dict] = []
        current_story: dict | None = None
        past_divider = False

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped == "---":
                past_divider = True
                continue
            if stripped.startswith("# ") and not past_divider:
                headline = stripped[2:].strip()
                continue
            if not past_divider:
                intro_lines.append(stripped)
                continue

            if stripped.startswith("### "):
                if current_story:
                    stories.append(current_story)
                header_text = stripped[4:].strip()
                match = re.match(
                    r"^\d+\.\s+\[([^\]]+)\]\(([^)]+)\)\s+\(([^|]+)\|\s*Score:\s*([^)]+)\)$",
                    header_text,
                )
                if match:
                    current_story = {
                        "title": match.group(1),
                        "url": match.group(2),
                        "source": match.group(3).strip(),
                        "score": match.group(4).strip(),
                        "summary": [],
                        "bullets": [],
                    }
                else:
                    current_story = {
                        "title": header_text,
                        "url": "#",
                        "source": "AI News",
                        "score": "",
                        "summary": [],
                        "bullets": [],
                    }
            elif stripped.startswith("- ") and current_story is not None:
                current_story["bullets"].append(stripped[2:].strip())
            elif current_story is not None:
                current_story["summary"].append(stripped)

        if current_story:
            stories.append(current_story)

        story_cards: list[str] = []
        for idx, st in enumerate(stories, start=1):
            badge_css = cls._badge_style(st["source"])
            score_html = (
                f"<span style='display:inline-block;padding:3px 10px;border-radius:999px;"
                f"font-size:12px;font-weight:600;background:#f3f4f6;color:#374151;margin-left:6px;'>"
                f"Score: {html.escape(st['score'])}</span>"
                if st["score"]
                else ""
            )
            bullets_html = "".join(
                f"<li style='margin:6px 0;color:#374151;'>{html.escape(b)}</li>"
                for b in st["bullets"]
            )
            summary_html = " ".join(html.escape(s) for s in st["summary"])
            story_cards.append(
                f"""
                <div style="background:#ffffff;border:1px solid #e5e7eb;border-radius:12px;padding:20px 22px;margin-bottom:16px;">
                  <div style="margin-bottom:10px;">
                    <span style="display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:600;{badge_css}">
                      {html.escape(st['source'])}
                    </span>
                    {score_html}
                  </div>
                  <h3 style="margin:0 0 10px 0;font-size:18px;line-height:1.35;">
                    <a href="{html.escape(st['url'])}" style="color:#111827;text-decoration:none;">
                      {idx}. {html.escape(st['title'])} &rarr;
                    </a>
                  </h3>
                  <p style="margin:0 0 12px 0;color:#4b5563;font-size:14.5px;line-height:1.6;">
                    {summary_html}
                  </p>
                  <ul style="margin:0;padding-left:18px;font-size:14px;line-height:1.55;">
                    {bullets_html}
                  </ul>
                </div>
                """
            )

        intro_html = " ".join(html.escape(x) for x in intro_lines)
        cards_joined = "\n".join(story_cards)

        return f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:24px 12px;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;color:#111827;">
  <div style="max-width:680px;margin:0 auto;">
    <div style="background:linear-gradient(135deg,#0f172a,#1e293b);color:#ffffff;border-radius:14px;padding:28px 28px 24px;margin-bottom:18px;">
      <div style="font-size:12px;letter-spacing:1.2px;text-transform:uppercase;color:#93c5fd;font-weight:700;margin-bottom:8px;">
        AI News Aggregator &bull; {today_str}
      </div>
      <h1 style="margin:0 0 12px 0;font-size:24px;line-height:1.3;color:#ffffff;">
        {html.escape(headline)}
      </h1>
      <p style="margin:0;font-size:15px;line-height:1.6;color:#cbd5e1;">
        {intro_html}
      </p>
    </div>

    {cards_joined}

    <div style="text-align:center;padding:16px 8px;color:#6b7280;font-size:12px;">
      Curated automatically by <strong>AI News Aggregator</strong> (Python &bull; PostgreSQL &bull; Gemini &bull; Docker)
    </div>
  </div>
</body>
</html>"""

    def _send_via_resend(self, subject: str, markdown_content: str) -> None:
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {self.resend_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": self.resend_from,
                "to": [self.email_to],
                "subject": subject,
                "text": markdown_content,
                "html": self._markdown_to_html(markdown_content),
            },
            timeout=20.0,
        )
        resp.raise_for_status()

    def send_digest(self, subject: str, markdown_content: str) -> bool:
        """Send the digest email via Resend (preferred) or SMTP."""
        if not self.is_configured():
            print(
                "Email skipped: set RESEND_API_KEY (or SMTP credentials) and EMAIL_TO in .env."
            )
            return False

        if self.resend_api_key:
            self._send_via_resend(subject, markdown_content)
            print(f"Email digest sent via Resend to {self.email_to}")
            return True

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.smtp_user
        msg["To"] = self.email_to
        msg.set_content(markdown_content)
        msg.add_alternative(self._markdown_to_html(markdown_content), subtype="html")

        if self.smtp_port == 465:
            with smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, timeout=20) as server:
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=20) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

        print(f"Email digest sent via SMTP to {self.email_to}")
        return True
