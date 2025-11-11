# Quant Digest

Quant Digest is a research and education focused pipeline that aggregates public
market data, engineers transparent features, ranks actionable stock ideas, and
delivers a daily digest via Markdown/PDF/email. No trading is executed.

## Features
- Build a configurable universe (S&P 500 or NASDAQ 100).
- Collect prices, fundamentals, analyst metrics, and lightweight sentiment from
  public sources like Yahoo Finance and reproducible heuristics.
- Engineer factors such as momentum, volume surge, trend regime, valuation, risk,
  and analyst expectations.
- Score and rank candidates with an explainable weighted model.
- Generate Markdown + PDF reports and optionally email them.
- Persist run history, weights, and cached prices in SQLite.
- Relearn weights monthly using stored outcomes.
- Provide CLI utilities for running the pipeline, regenerating reports, and
  running a placeholder backtest.

## Project Structure
```
quant_digest/
├── app.py
├── config.py
├── data_sources/
│   ├── yahoo.py
│   └── news.py
├── ranking/
│   ├── features.py
│   ├── scorer.py
│   └── learn.py
├── reporting/
│   ├── render_markdown.py
│   ├── render_pdf.py
│   └── emailer.py
├── storage/
│   ├── db.py
│   └── schemas.py
├── utils/
│   ├── dates.py
│   ├── log.py
│   └── web.py
└── tests/
```

## Getting Started

### Prerequisites
- Python 3.11
- A `.env` file at the repository root (see below)

### Installation
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Environment Configuration
Create a `.env` file with the following keys (values are examples):
```ini
REPORT_TO_EMAIL="your_email@example.com"
SMTP_HOST="smtp.gmail.com"
SMTP_PORT=587
SMTP_USERNAME="..."
SMTP_PASSWORD="..."
NEWS_API_KEY=""
MAX_TICKERS=50
UNIVERSE="S&P500"
DATABASE_PATH="quant_digest.db"
OUTPUT_DIR="output"
```

## Usage

Run the full pipeline, generate the report, and send an email:
```bash
python -m quant_digest.app run --email
```

Regenerate a report for a previous run:
```bash
python -m quant_digest.app report --date 2024-05-01
```

Relearn weights using stored performance:
```bash
python -m quant_digest.app relearn
```

Backtest stored suggestions (placeholder analytics):
```bash
python -m quant_digest.app backtest --days 120
```

All generated outputs live under `output/YYYY-MM-DD/` and include:
- `digest.md`
- `digest.pdf`
- `shortlist.csv`

The SQLite database (`quant_digest.db` by default) stores runs, suggestions,
weights, and cached prices for reproducibility.

## Tests
```bash
pytest
```

## Disclaimer
This repository is for research and educational purposes only. It does not
constitute investment advice, nor does it place trades on your behalf.
