"""Feature engineering for ranking model."""
from __future__ import annotations

from datetime import date
from typing import Iterable

import numpy as np
import pandas as pd

from quant_digest.storage.schemas import FeatureVector


def compute_features(
    price_data: pd.DataFrame,
    fundamentals: dict[str, dict],
    analyst_data: dict[str, dict],
    sentiment: dict[str, float | None],
) -> list[FeatureVector]:
    """Compute feature vectors for each ticker given raw inputs."""
    if price_data.empty:
        return []

    features: list[FeatureVector] = []
    price_data = price_data.copy()
    price_data.sort_values(["Ticker", "date"], inplace=True)

    grouped = price_data.groupby("Ticker")
    for ticker, df in grouped:
        if len(df) < 21:
            continue
        df = df.set_index("date")
        close = df["close"].astype(float)
        volume = df["volume"].astype(float)

        momentum_1d = close.pct_change(1).iloc[-1]
        momentum_5d = close.pct_change(5).iloc[-1]
        momentum_20d = close.pct_change(20).iloc[-1]

        avg_volume = volume.rolling(20).mean().iloc[-1]
        volume_surge = volume.iloc[-1] / avg_volume if avg_volume else None

        sma_short = close.rolling(5).mean().iloc[-1]
        sma_long = close.rolling(20).mean().iloc[-1]
        trend_regime = float(sma_short > sma_long)

        daily_returns = close.pct_change().dropna()
        volatility = daily_returns.std() * np.sqrt(252)
        risk_inverse_vol = float(1 / volatility) if volatility else None

        fund = fundamentals.get(ticker, {})
        analyst = analyst_data.get(ticker, {})
        sentiment_value = sentiment.get(ticker)

        trailing_pe = fund.get("trailingPE") or fund.get("forwardPE")
        valuation_tilt = float(1 / trailing_pe) if trailing_pe else None

        feature = FeatureVector(
            ticker=ticker,
            date=df.index[-1].date() if hasattr(df.index[-1], "date") else df.index[-1],
            momentum_1d=_safe_float(momentum_1d),
            momentum_5d=_safe_float(momentum_5d),
            momentum_20d=_safe_float(momentum_20d),
            volume_surge=_safe_float(volume_surge),
            trend_regime=_safe_float(trend_regime),
            analyst_mean=_safe_float(analyst.get("recommendationMean")),
            target_upside_pct=_safe_float(analyst.get("targetUpside")),
            valuation_tilt=_safe_float(valuation_tilt),
            risk_inverse_vol=_safe_float(risk_inverse_vol),
            news_sentiment=_safe_float(sentiment_value),
        )
        features.append(feature)
    return features


def _safe_float(value) -> float | None:
    if value is None:
        return None
    try:
        if np.isnan(value):
            return None
    except TypeError:
        pass
    return float(value)
