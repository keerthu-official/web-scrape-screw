"""Streamlit UI for web-scraper-crew."""

from __future__ import annotations

import contextlib
import io
import os
import re
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from main import run as run_crew
from tools import compute_book_stats

load_dotenv()

CSV_PATH = Path("books.csv")
REPORT_PATH = Path("report.md")
ANSI_ESCAPE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def _strip_ansi(text: str) -> str:
    return ANSI_ESCAPE.sub("", text)


st.set_page_config(page_title="Web Scraper Crew", page_icon="📚", layout="wide")

st.title("📚 Web Scraper Crew")
st.caption("A sequential CrewAI pipeline: Scraper → Analyst → Writer")

with st.sidebar:
    st.header("Configuration")
    model = os.getenv("MODEL", "openai/gpt-4o-mini")
    st.text_input("Model (from .env)", value=model, disabled=True)
    target_url = st.text_input(
        "Target URL",
        value=os.getenv("TARGET_URL", ""),
        placeholder="https://example.com",
    )
    run_clicked = st.button("Run Scraper Crew", type="primary", width="stretch")
    st.info(
        "Enter any URL above to run dynamically. Set `MODEL` and your provider "
        "API key in `.env`. Live agent logs and report output appear in the main panel."
    )

if run_clicked:
    url = target_url.strip()
    if not url:
        st.warning("Please enter a URL in the sidebar before running.")
    else:
        csv_mtime_before = CSV_PATH.stat().st_mtime if CSV_PATH.exists() else None
        log_buffer = io.StringIO()

        with st.spinner(f"Running Scraper → Analyst → Writer on {url}..."):
            try:
                with contextlib.redirect_stdout(log_buffer), contextlib.redirect_stderr(log_buffer):
                    final_output = run_crew(url)

                csv_mtime_after = CSV_PATH.stat().st_mtime if CSV_PATH.exists() else None
                st.session_state["last_url"] = url
                st.session_state["last_logs"] = _strip_ansi(log_buffer.getvalue())
                st.session_state["last_output"] = final_output
                st.session_state["csv_updated"] = (
                    csv_mtime_after is not None and csv_mtime_after != csv_mtime_before
                )
                st.success(f"Crew finished scraping {url}!")
            except Exception as exc:
                st.session_state["last_url"] = url
                st.session_state["last_logs"] = _strip_ansi(log_buffer.getvalue())
                st.error(f"Error running crew: {exc}")


if st.session_state.get("last_url"):
    st.caption(f"Last run URL: `{st.session_state['last_url']}`")

if CSV_PATH.exists():
    df = pd.read_csv(CSV_PATH)
    has_book_cols = {"title", "price", "rating"}.issubset(df.columns) and len(df) > 0
    if has_book_cols and st.session_state.get("csv_updated", True):
        stats = compute_book_stats(df.to_dict(orient="records"), csv_path=str(CSV_PATH))
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Books", stats.get("total_books", 0))
        col2.metric("Average Price", f"£{stats.get('avg_price', 0):.2f}")
        col3.metric(
            "Price Range",
            f"£{stats.get('min_price', 0):.2f} – £{stats.get('max_price', 0):.2f}",
        )
        five_star = stats.get("rating_counts", {}).get("5", 0)
        col4.metric("5-Star Books", five_star)

tab_report, tab_data, tab_logs = st.tabs(["Report (report.md)", "Books Data", "Live Agent Logs"])

with tab_report:
    if REPORT_PATH.exists():
        st.markdown(REPORT_PATH.read_text(encoding="utf-8"))
    elif st.session_state.get("last_output"):
        st.markdown(st.session_state["last_output"])
    else:
        st.info("No `report.md` found yet. Enter a URL in the sidebar and click **Run Scraper Crew**.")

with tab_data:
    if CSV_PATH.exists():
        if not st.session_state.get("csv_updated", True):
            st.info(
                "Note: the latest run did not update `books.csv` "
                "(no `article.product_pod` book cards found on that URL). "
                "Showing the previous `books.csv` below."
            )
        df = pd.read_csv(CSV_PATH)
        if "rating" in df.columns:
            selected_ratings = st.multiselect(
                "Filter by star rating",
                options=[1, 2, 3, 4, 5],
                default=[1, 2, 3, 4, 5],
            )
            filtered = df[df["rating"].isin(selected_ratings)]
        else:
            filtered = df
        st.dataframe(filtered, width="stretch", hide_index=True)
    else:
        st.info("No `books.csv` found yet. Structured book catalogs will save records here.")

with tab_logs:
    logs = st.session_state.get("last_logs", "")
    if logs:
        st.code(logs, language="text")
    else:
        st.info("Click **Run Scraper Crew** in the sidebar to see the full Scraper → Analyst → Writer logs here.")
