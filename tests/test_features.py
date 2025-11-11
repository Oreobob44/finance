from datetime import date

import pandas as pd

from quant_digest.ranking import features as features_mod


def test_compute_features_generates_expected_keys():
    data = pd.DataFrame(
        {
            "Ticker": ["ABC"] * 25,
            "date": pd.date_range("2024-01-01", periods=25).date,
            "close": [100 + i for i in range(25)],
            "volume": [1_000_000 + 1000 * i for i in range(25)],
        }
    )
    fundamentals = {"ABC": {"trailingPE": 20.0}}
    analyst = {"ABC": {"recommendationMean": 2.5, "targetUpside": 0.1}}
    sentiment = {"ABC": 0.05}

    features = features_mod.compute_features(data, fundamentals, analyst, sentiment)
    assert len(features) == 1
    fv = features[0]
    assert fv.ticker == "ABC"
    assert fv.momentum_1d is not None
    assert fv.valuation_tilt == 1 / 20.0
