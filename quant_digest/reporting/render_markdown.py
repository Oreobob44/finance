"""Markdown report generation using Jinja2."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

from jinja2 import Environment, PackageLoader, select_autoescape

from quant_digest.storage.schemas import Suggestion


REPORT_TEMPLATE = """
# Daily Stock Research Digest – {{ run_date }}

## Summary
- Universe: {{ universe }}
- Candidates evaluated: {{ candidate_count }}
- Top picks: {{ suggestions|length }}

## Top Suggestions

| Rank | Ticker | Score | 1D Mom | 5D Mom | Volume Surge | Trend | Analyst Mean | Target Upside | Valuation Tilt | Risk Inv Vol | Sentiment |
| ---- | ------ | ----- | ------ | ------ | ------------ | ----- | ------------ | ------------- | -------------- | ------------ | --------- |
{% for suggestion in suggestions %}
| {{ suggestion.rank }} | {{ suggestion.ticker }} | {{ '%.3f' % suggestion.score }} | {{ format_feature(suggestion, 'momentum_1d') }} | {{ format_feature(suggestion, 'momentum_5d') }} | {{ format_feature(suggestion, 'volume_surge') }} | {{ format_feature(suggestion, 'trend_regime') }} | {{ format_feature(suggestion, 'analyst_mean') }} | {{ format_feature(suggestion, 'target_upside_pct') }} | {{ format_feature(suggestion, 'valuation_tilt') }} | {{ format_feature(suggestion, 'risk_inverse_vol') }} | {{ format_feature(suggestion, 'news_sentiment') }} |
{% endfor %}

## Methodology

Scores are computed from normalized features covering momentum, volume, trend,
valuation, analyst expectations, risk, and sentiment. Feature weights are stored
in the SQLite database and may evolve via the relearn command.

## Disclaimer

This research digest is for educational purposes only. It does not constitute
investment advice, solicitation, or an offer to buy or sell securities.
"""


def format_feature(suggestion: Suggestion, key: str) -> str:
    if not suggestion.features:
        return "—"
    value = getattr(suggestion.features, key, None)
    if value is None:
        return "—"
    return f"{value:.2f}"


def render_markdown(
    suggestions: Iterable[Suggestion],
    run_date: date,
    output_dir: Path,
    universe: str,
    candidate_count: int,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    env = Environment(autoescape=select_autoescape(enabled_extensions=("md",)))
    template = env.from_string(REPORT_TEMPLATE)

    content = template.render(
        run_date=run_date.isoformat(),
        universe=universe,
        suggestions=list(suggestions),
        candidate_count=candidate_count,
        format_feature=format_feature,
    )

    output_path = output_dir / "digest.md"
    output_path.write_text(content, encoding="utf-8")
    return output_path
