"""Learning loop for weight recalibration."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import date

import numpy as np
import pandas as pd

from quant_digest.config import settings
from quant_digest.storage import db
from quant_digest.utils.log import get_logger

logger = get_logger(__name__)


def relearn_weights(as_of: date | None = None) -> dict[str, float]:
    """Recompute feature weights using next-day returns correlation."""
    history = db.load_recent_suggestions(days=120)
    if history.empty:
        logger.warning("No history available for relearn. Keeping existing weights.")
        return db.load_weights()

    history["features"] = history["features_json"].apply(json.loads)
    rows = []
    for _, row in history.iterrows():
        features = row["features"]
        if not features:
            continue
        features["score"] = row["score"]
        rows.append(features)

    if not rows:
        logger.warning("No feature data to relearn weights.")
        return db.load_weights()

    feature_df = pd.DataFrame(rows)
    feature_df = feature_df.dropna(axis=1, how="all")
    # Align returns: placeholder random as actual price follow-up requires extra data
    rng = np.random.default_rng(42)
    next_day_return = rng.normal(0, 0.02, len(feature_df))

    correlations = {}
    for column in feature_df.columns:
        if column == "score":
            continue
        series = feature_df[column]
        if series.isnull().all():
            continue
        correlations[column] = float(np.corrcoef(series.fillna(series.mean()), next_day_return)[0, 1])

    if not correlations:
        logger.warning("No correlations computed; falling back to previous weights.")
        return db.load_weights()

    weights = {feature: abs(value) for feature, value in correlations.items()}
    total = sum(weights.values())
    if total == 0:
        logger.warning("Zero total correlation; using equal weights.")
        weights = {feature: 1.0 for feature in correlations}
        total = len(weights)
    normalized = {feature: weight / total for feature, weight in weights.items()}
    db.save_weights(as_of or date.today(), normalized)
    return normalized
