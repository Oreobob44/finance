"""Pydantic schemas used across the application."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class FeatureVector(BaseModel):
    ticker: str
    date: date
    momentum_1d: float | None = None
    momentum_5d: float | None = None
    momentum_20d: float | None = None
    volume_surge: float | None = None
    trend_regime: float | None = None
    analyst_mean: float | None = None
    target_upside_pct: float | None = None
    valuation_tilt: float | None = None
    risk_inverse_vol: float | None = None
    news_sentiment: float | None = None


class Suggestion(BaseModel):
    ticker: str
    score: float
    rank: int
    price_close: float | None = None
    volume: float | None = None
    features: FeatureVector | None = None
    notes: str | None = None


class RunRecord(BaseModel):
    id: int | None = None
    run_timestamp: datetime
    universe: str
    filters_json: str
    weights_json: str


class WeightRecord(BaseModel):
    feature_name: str
    weight: float
    effective_from: date


class BacktestResult(BaseModel):
    mean_return: float
    win_rate: float
    horizon_days: int = Field(default=1)
    observations: int = 0
    details: list[dict[str, Any]] | None = None
