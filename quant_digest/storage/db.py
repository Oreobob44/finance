"""SQLite storage helpers."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Iterable, Iterator

import pandas as pd

from quant_digest.config import settings
from quant_digest.storage.schemas import Suggestion
from quant_digest.utils.log import get_logger

logger = get_logger(__name__)


SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_timestamp TEXT NOT NULL,
    universe TEXT NOT NULL,
    filters_json TEXT,
    weights_json TEXT
);

CREATE TABLE IF NOT EXISTS suggestions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    ticker TEXT NOT NULL,
    score REAL NOT NULL,
    rank INTEGER NOT NULL,
    features_json TEXT,
    price_close REAL,
    volume REAL,
    FOREIGN KEY(run_id) REFERENCES runs(id)
);

CREATE TABLE IF NOT EXISTS weights (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    effective_from TEXT NOT NULL,
    feature_name TEXT NOT NULL,
    weight REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS prices_cache (
    ticker TEXT NOT NULL,
    date TEXT NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume REAL,
    PRIMARY KEY (ticker, date)
);
"""


@contextmanager
def get_connection(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    db_path = path or settings.database_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        yield conn
    finally:
        conn.commit()
        conn.close()


def init_db(path: Path | None = None) -> None:
    with get_connection(path) as conn:
        conn.executescript(SCHEMA)


def record_run(universe: str, filters: dict, weights: dict) -> int:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO runs (run_timestamp, universe, filters_json, weights_json) VALUES (?, ?, ?, ?)",
            (
                datetime.utcnow().isoformat(),
                universe,
                json.dumps(filters),
                json.dumps(weights),
            ),
        )
        return cur.lastrowid


def save_suggestions(run_id: int, suggestions: Iterable[Suggestion]) -> None:
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO suggestions (run_id, ticker, score, rank, features_json, price_close, volume)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    run_id,
                    s.ticker,
                    s.score,
                    s.rank,
                    json.dumps(s.features.model_dump() if s.features else {}),
                    s.price_close,
                    s.volume,
                )
                for s in suggestions
            ],
        )


def load_weights() -> dict[str, float]:
    with get_connection() as conn:
        cur = conn.execute(
            "SELECT feature_name, weight FROM weights ORDER BY effective_from DESC"
        )
        weights: dict[str, float] = {}
        for feature, weight in cur.fetchall():
            if feature not in weights:
                weights[feature] = weight
        return weights


def save_weights(effective_from: date, weights: dict[str, float]) -> None:
    with get_connection() as conn:
        conn.executemany(
            "INSERT INTO weights (effective_from, feature_name, weight) VALUES (?, ?, ?)",
            [
                (
                    effective_from.isoformat(),
                    feature,
                    float(weight),
                )
                for feature, weight in weights.items()
            ],
        )


def cache_prices(df: pd.DataFrame) -> None:
    if df.empty:
        return
    with get_connection() as conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO prices_cache (ticker, date, open, high, low, close, volume)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["Ticker"],
                    row["date"].isoformat() if isinstance(row["date"], date) else str(row["date"]),
                    row.get("open"),
                    row.get("high"),
                    row.get("low"),
                    row.get("close"),
                    row.get("volume"),
                )
                for _, row in df.iterrows()
            ],
        )


def fetch_cached_prices(ticker: str, start: date, end: date) -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            """
            SELECT * FROM prices_cache
            WHERE ticker = ? AND date BETWEEN ? AND ?
            ORDER BY date
            """,
            conn,
            params=(ticker, start.isoformat(), end.isoformat()),
        )
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"]).dt.date
    return df


def load_recent_suggestions(days: int = 30) -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            """
            SELECT runs.run_timestamp, runs.universe, suggestions.*
            FROM suggestions
            JOIN runs ON runs.id = suggestions.run_id
            WHERE run_timestamp >= datetime('now', ?)
            ORDER BY run_timestamp DESC, rank ASC
            """,
            conn,
            params=(f"-{days} day",),
        )
    return df
