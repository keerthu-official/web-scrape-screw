# web-scraper-crew

A beginner Python project using **CrewAI** (`crewai[tools]`) to scrape the first page of [books.toscrape.com](https://books.toscrape.com), save structured records to `books.csv`, calculate exact statistics in Python, and generate a short `report.md`.

## How It Works (Sequential Pipeline)

1. **Scraper** — uses `ScrapeWebsiteTool` to read the first page of `https://books.toscrape.com`.
2. **Analyst** — turns the scraped data into structured records (`title`, `price`, `rating`). Because plain text omits CSS-based star ratings (`p.star-rating`), it uses the custom `ExtractBookRatingsTool` (`requests` + `BeautifulSoup`) to read the HTML, then calls `SaveBooksAndStatsTool` to write `books.csv` and calculate statistics **in Python**.
3. **Writer** — reads only the Python-calculated JSON stats and writes a concise summary to `report.md`.

## Project Structure

```text
web-scraper-crew/
├── config/
│   ├── agents.yaml       # Agent roles, goals, and backstories
│   └── tasks.yaml        # Task descriptions and output_file
├── tools.py              # Custom HTML rating extractor & Python stats/CSV tool
├── crew.py               # @CrewBase sequential crew definition
├── main.py               # CLI entrypoint
├── app.py                # Streamlit UI
├── requirements.txt      # Python dependencies
├── .env.example          # API key & MODEL template
└── README.md
```

## Setup

> **Python version note:** CrewAI requires Python `>=3.10` and `<3.14` (e.g., Python 3.12 or 3.13).

### 1. Create a virtual environment & install dependencies

Using `pip`:
```bash
cd web-scraper-crew
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Or using `uv` (recommended by CrewAI docs):
```bash
cd web-scraper-crew
uv venv --python 3.12
.venv\Scripts\activate
uv pip install -r requirements.txt
```

### 2. Configure `.env`

Copy `.env.example` to `.env` and add your API key and preferred model:

```bash
copy .env.example .env
```

Example `.env`:
```env
MODEL=openai/gpt-4o-mini
OPENAI_API_KEY=sk-...
```

## Run

### CLI
```bash
python main.py
```

Outputs:
- `books.csv` (`title`, `price`, `rating`)
- `report.md` (summary written from Python-computed statistics)

### Streamlit App
```bash
streamlit run app.py
```
