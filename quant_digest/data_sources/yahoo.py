"""Yahoo Finance data access wrappers."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Iterable

import pandas as pd
import yfinance as yf

from quant_digest.utils.log import get_logger

logger = get_logger(__name__)


UNIVERSE_SOURCES = {
    "S&P500": "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
    "NASDAQ100": "https://en.wikipedia.org/wiki/Nasdaq-100",
}


def get_universe(universe: str = "S&P500") -> list[str]:
    """Return a list of tickers for the requested universe."""
    url = UNIVERSE_SOURCES.get(universe.upper(), UNIVERSE_SOURCES["S&P500"])
    tables = pd.read_html(url)
    # Both pages list tickers in the first table
    tickers = tables[0].iloc[:, 0].astype(str).str.replace(".", "-", regex=False)
    return sorted(tickers.unique())


def fetch_price_history(tickers: Iterable[str], start: date, end: date) -> pd.DataFrame:
    """Download daily OHLCV data for tickers between start and end dates."""
    tickers = list(tickers)
    if not tickers:
        return pd.DataFrame()

    data = yf.download(
        tickers=tickers,
        start=start,
        end=end + timedelta(days=1),
        auto_adjust=False,
        group_by="ticker",
        threads=True,
        progress=False,
    )
    # Normalize multiindex columns to flat columns with ticker first
    if isinstance(data.columns, pd.MultiIndex):
        data = data.stack(level=0).rename_axis(["Date", "Ticker"]).reset_index()
    else:
        data = data.reset_index()
        data.insert(0, "Ticker", tickers[0])
    data.rename(columns={
        "Adj Close": "AdjClose",
        "Date": "date",
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
    }, inplace=True)
    data["date"] = pd.to_datetime(data["date"]).dt.date
    return data


def fetch_fundamentals(ticker: str) -> dict:
    ticker_obj = yf.Ticker(ticker)
    info = ticker_obj.info or {}
    keys = [
        "trailingPE",
        "forwardPE",
        "marketCap",
        "dividendYield",
        "beta",
    ]
    return {k: info.get(k) for k in keys}


def fetch_analyst_data(ticker: str) -> dict:
    ticker_obj = yf.Ticker(ticker)
    rec = ticker_obj.recommendations_summary or {}
    info = ticker_obj.info or {}
    mean_target = info.get("targetMeanPrice")
    current_price = info.get("currentPrice") or info.get("regularMarketPrice")
    target_upside = None
    if mean_target and current_price:
        target_upside = (mean_target - current_price) / current_price
    return {
        "recommendationMean": rec.get("mean"),
        "targetMeanPrice": mean_target,
        "targetUpside": target_upside,
    }
