"""Scoring engine for Quant Digest."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd

from quant_digest.storage.schemas import FeatureVector, Suggestion

DEFAULT_WEIGHTS: dict[str, float] = {
    "momentum_1d": 0.1,
    "momentum_5d": 0.1,
    "momentum_20d": 0.05,
    "volume_surge": 0.15,
    "trend_regime": 0.1,
    "analyst_mean": 0.1,
    "target_upside_pct": 0.1,
    "valuation_tilt": 0.1,
    "risk_inverse_vol": 0.1,
    "news_sentiment": 0.1,
}

TARGET_WEIGHTS = {
    "momentum": 0.25,
    "volume_surge": 0.15,
    "trend_regime": 0.1,
    "analyst": 0.2,
    "valuation": 0.1,
    "risk": 0.1,
    "sentiment": 0.1,
}


@dataclass
class ScoredFeature:
    feature: FeatureVector
    score: float


def normalize_features(features: list[FeatureVector]) -> pd.DataFrame:
    df = pd.DataFrame([f.model_dump() for f in features])
    df.set_index("ticker", inplace=True)
    for column in df.columns:
        if column in {"ticker", "date"}:
            continue
        series = df[column]
        if series.isnull().all():
            continue
        mean = series.mean()
        std = series.std()
        if std == 0 or np.isnan(std):
            df[column] = series.fillna(mean)
        else:
            df[column] = (series.fillna(mean) - mean) / std
    return df


def score_features(features: list[FeatureVector], weights: dict[str, float] | None = None) -> list[Suggestion]:
    if not features:
        return []
    weights = weights or DEFAULT_WEIGHTS
    df = normalize_features(features)
    df["score"] = 0.0
    for feature_name, weight in weights.items():
        if feature_name not in df.columns:
            continue
        df["score"] += df[feature_name] * weight
    df.sort_values("score", ascending=False, inplace=True)

    suggestions: list[Suggestion] = []
    for rank, (ticker, row) in enumerate(df.iterrows(), start=1):
        feature_obj = next(f for f in features if f.ticker == ticker)
        suggestions.append(
            Suggestion(
                ticker=ticker,
                score=float(row["score"]),
                rank=rank,
                price_close=None,
                volume=None,
                features=feature_obj,
            )
        )
    return suggestions
