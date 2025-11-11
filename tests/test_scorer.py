from datetime import date

from quant_digest.ranking import scorer
from quant_digest.storage.schemas import FeatureVector


def test_score_features_returns_sorted_suggestions():
    features = [
        FeatureVector(ticker="AAA", date=date.today(), momentum_1d=1, momentum_5d=1, momentum_20d=1, volume_surge=1, trend_regime=1, analyst_mean=1, target_upside_pct=1, valuation_tilt=1, risk_inverse_vol=1, news_sentiment=1),
        FeatureVector(ticker="BBB", date=date.today(), momentum_1d=-1, momentum_5d=-1, momentum_20d=-1, volume_surge=-1, trend_regime=-1, analyst_mean=-1, target_upside_pct=-1, valuation_tilt=-1, risk_inverse_vol=-1, news_sentiment=-1),
    ]

    suggestions = scorer.score_features(features)
    assert suggestions[0].ticker == "AAA"
    assert suggestions[0].score > suggestions[1].score


def test_normalize_features_handles_constant_columns():
    features = [
        FeatureVector(ticker="AAA", date=date.today(), momentum_1d=1, momentum_5d=1, momentum_20d=1, volume_surge=1, trend_regime=1, analyst_mean=1, target_upside_pct=1, valuation_tilt=1, risk_inverse_vol=1, news_sentiment=1),
        FeatureVector(ticker="BBB", date=date.today(), momentum_1d=1, momentum_5d=1, momentum_20d=1, volume_surge=1, trend_regime=1, analyst_mean=1, target_upside_pct=1, valuation_tilt=1, risk_inverse_vol=1, news_sentiment=1),
    ]

    df = scorer.normalize_features(features)
    assert not df.isnull().any().any()
