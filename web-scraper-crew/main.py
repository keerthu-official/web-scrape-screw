"""CLI entrypoint for web-scraper-crew."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def run(target_url: str) -> str:
    """Load environment settings, run the CrewAI pipeline, and return report text."""
    load_dotenv()

    url = target_url.strip()
    if not url:
        raise ValueError(
            "No target URL provided. Pass it as a CLI argument "
            "(python main.py <url>), set TARGET_URL in .env, or enter it when prompted."
        )

    model = os.getenv("MODEL", "openai/gpt-4o-mini")
    print(f"Using model: {model}")
    print(f"Target URL : {url}")

    # Import after load_dotenv() so CrewAI/LiteLLM see environment variables.
    from crew import WebScraperCrew

    result = WebScraperCrew().crew().kickoff(inputs={"target_url": url})

    report_path = Path("report.md")
    csv_path = Path("books.csv")

    if csv_path.exists():
        print(f"Saved CSV   : {csv_path.resolve()}")
    if report_path.exists():
        print(f"Saved report: {report_path.resolve()}")

    return str(result)


if __name__ == "__main__":
    load_dotenv()
    if len(sys.argv) > 1:
        url = sys.argv[1].strip()
    else:
        url = os.getenv("TARGET_URL", "").strip()
        if not url:
            url = input("Enter URL to scrape: ").strip()

    output = run(url)
    print("\n--- Final Output ---\n")
    print(output)
