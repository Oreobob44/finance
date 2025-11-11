"""News sentiment fetching (placeholder friendly)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np

from quant_digest.utils.log import get_logger

logger = get_logger(__name__)


@dataclass
class SentimentResult:
    ticker: str
    sentiment: float | None


def fetch_sentiment(tickers: Iterable[str], api_key: str | None = None) -> dict[str, float | None]:
    """Return neutral sentiment scores for now.

    The implementation is intentionally conservative because most free news
    APIs require registration. The function emits neutral sentiment but keeps
    the structure ready for future integrations.
    """

    results: dict[str, float | None] = {}
    for ticker in tickers:
        # placeholder: neutral sentiment with slight random noise for ranking variety
        rng = np.random.default_rng(hash(ticker) & 0xFFFF)
        results[ticker] = float(rng.normal(0.0, 0.05))
    return results
