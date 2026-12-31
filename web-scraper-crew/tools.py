"""Custom CrewAI tools and Python statistics helpers for web-scraper-crew."""

from __future__ import annotations

import csv
import json
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import List, Type

import requests
from bs4 import BeautifulSoup
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}


def extract_books_from_html(url: str, timeout: int = 15) -> List[dict]:
    """Fetch a page and extract structured product/book cards (title, price, rating) if present."""
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    # Force UTF-8 so the £ symbol is decoded properly instead of "Â£".
    response.encoding = "utf-8"

    soup = BeautifulSoup(response.text, "html.parser")
    books: List[dict] = []

    for article in soup.select("article.product_pod"):
        title_tag = article.select_one("h3 a")
        price_tag = article.select_one("p.price_color")
        rating_tag = article.select_one("p.star-rating")

        if not title_tag or not price_tag:
            continue

        title = title_tag.get("title", "").strip() or title_tag.get_text(strip=True)

        price_text = price_tag.get_text(strip=True)
        match = re.search(r"(\d+(?:\.\d+)?)", price_text)
        price = round(float(match.group(1)), 2) if match else 0.0

        rating = 0
        if rating_tag:
            for cls in rating_tag.get("class", []):
                if cls in RATING_MAP:
                    rating = RATING_MAP[cls]
                    break

        books.append(
            {
                "title": title,
                "price": price,
                "rating": rating,
            }
        )

    return books


def compute_book_stats(books: List[dict], csv_path: str = "books.csv") -> dict:
    """Compute exact summary statistics from book records in Python."""
    if not books:
        return {
            "total_books": 0,
            "price_currency": "GBP",
            "csv_path": csv_path,
            "error": "No book records provided.",
        }

    prices = [float(b["price"]) for b in books]
    min_book = min(books, key=lambda b: float(b["price"]))
    max_book = max(books, key=lambda b: float(b["price"]))

    counts = Counter(int(b["rating"]) for b in books)
    rating_counts = {str(star): counts.get(star, 0) for star in range(1, 6)}

    max_rating = max(int(b["rating"]) for b in books)
    top_rated_books = sorted(
        [
            {
                "title": str(b["title"]),
                "price": round(float(b["price"]), 2),
                "rating": int(b["rating"]),
            }
            for b in books
            if int(b["rating"]) == max_rating
        ],
        key=lambda b: (b["price"], b["title"]),
    )

    return {
        "total_books": len(books),
        "price_currency": "GBP",
        "min_price": round(min(prices), 2),
        "min_price_book": str(min_book["title"]),
        "max_price": round(max(prices), 2),
        "max_price_book": str(max_book["title"]),
        "avg_price": round(statistics.mean(prices), 2),
        "median_price": round(statistics.median(prices), 2),
        "rating_counts": rating_counts,
        "highest_rating": max_rating,
        "top_rated_count": len(top_rated_books),
        "top_rated_books": top_rated_books,
        "csv_path": csv_path,
    }


def save_books_csv(books: List[dict], output_path: str = "books.csv") -> str:
    """Save structured book records to a UTF-8 CSV file."""
    path = Path(output_path)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "price", "rating"])
        writer.writeheader()
        for book in books:
            writer.writerow(
                {
                    "title": str(book["title"]).strip(),
                    "price": f"{float(book['price']):.2f}",
                    "rating": int(book["rating"]),
                }
            )
    return str(path)


class ExtractBookRatingsInput(BaseModel):
    """Input schema for ExtractBookRatingsTool."""

    url: str = Field(
        ...,
        description="URL of the webpage to parse HTML from.",
    )


class ExtractBookRatingsTool(BaseTool):
    """Custom tool that reads raw HTML to capture star ratings and full titles."""

    name: str = "Extract Book Ratings from HTML"
    description: str = (
        "Fetches raw HTML from any given URL and extracts book/product cards "
        "(full title, numeric price, and star rating 1-5 from p.star-rating CSS "
        "classes) when present. Use this whenever ScrapeWebsiteTool text omits "
        "ratings or truncates titles."
    )
    args_schema: Type[BaseModel] = ExtractBookRatingsInput

    def _run(self, url: str) -> str:
        try:
            books = extract_books_from_html(url)
            if not books:
                return json.dumps(
                    {
                        "source_url": url,
                        "count": 0,
                        "books": [],
                        "note": (
                            "No article.product_pod book cards found in the HTML. "
                            "Use the raw text from ScrapeWebsiteTool to summarize "
                            "this webpage instead."
                        ),
                    },
                    indent=2,
                )
            return json.dumps(
                {
                    "source_url": url,
                    "count": len(books),
                    "books": books,
                },
                indent=2,
            )
        except Exception as exc:
            return json.dumps({"error": f"Failed to extract HTML ratings: {exc}"})


class BookRecord(BaseModel):
    """A single structured book record."""

    title: str = Field(..., description="Full book title.")
    price: float = Field(..., description="Numeric book price in GBP.")
    rating: int = Field(..., ge=0, le=5, description="Star rating from 1 to 5.")


class SaveBooksAndStatsInput(BaseModel):
    """Input schema for SaveBooksAndStatsTool."""

    books: List[BookRecord] = Field(
        ...,
        description="List of structured book records with title, price, and rating.",
    )
    output_path: str = Field(
        default="books.csv",
        description="Output CSV file path.",
    )


class SaveBooksAndStatsTool(BaseTool):
    """Saves structured book records to books.csv and computes stats in Python."""

    name: str = "Save Books and Compute Stats"
    description: str = (
        "Saves a list of structured book records (title, price, rating) to "
        "books.csv and returns exact Python-calculated statistics as JSON "
        "(min, max, average, median price, rating counts, and top-rated books)."
    )
    args_schema: Type[BaseModel] = SaveBooksAndStatsInput

    def _run(self, books: List[BookRecord], output_path: str = "books.csv") -> str:
        try:
            records = [
                book.model_dump() if isinstance(book, BaseModel) else dict(book)
                for book in books
            ]
            csv_path = save_books_csv(records, output_path=output_path)
            stats = compute_book_stats(records, csv_path=csv_path)
            return json.dumps(stats, indent=2)
        except Exception as exc:
            return json.dumps({"error": f"Failed to save CSV or compute stats: {exc}"})
