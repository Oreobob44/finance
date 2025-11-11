"""Date helper utilities for Quant Digest."""
from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd


def today() -> date:
    """Return today's date (UTC)."""
    return datetime.utcnow().date()


def previous_trading_days(end: date, lookback: int) -> list[date]:
    """Return a list of previous trading days using pandas market calendar."""
    # Use pandas bdate_range to approximate trading days.
    rng = pd.bdate_range(end=end, periods=lookback + 1)
    # Exclude the end date
    return [d.date() for d in rng[:-1]]


def date_range(start: date, end: date) -> list[date]:
    if start > end:
        raise ValueError("start must be before end")
    delta = (end - start).days
    return [start + timedelta(days=i) for i in range(delta + 1)]
