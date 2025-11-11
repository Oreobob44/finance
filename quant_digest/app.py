"""CLI entrypoint for Quant Digest."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Optional

import click
import pandas as pd
import numpy as np

from quant_digest.config import settings
from quant_digest.data_sources import news, yahoo
from quant_digest.ranking import features as features_mod
from quant_digest.ranking import learn, scorer
from quant_digest.reporting import emailer, render_markdown, render_pdf
from quant_digest.storage import db
from quant_digest.storage.schemas import BacktestResult, FeatureVector, Suggestion
from quant_digest.utils import dates
from quant_digest.utils.log import configure_logging, get_logger

logger = get_logger(__name__)


@click.group()
def cli() -> None:
    """Quant Digest command line interface."""


@cli.command()
@click.option("--universe", type=click.Choice(["S&P500", "NASDAQ100"], case_sensitive=False), default=None)
@click.option("--top", "top_n", type=int, default=10)
@click.option("--email/--no-email", default=False)
@click.option("--lookback", type=int, default=90, help="Number of calendar days to request from Yahoo")
def run(universe: Optional[str], top_n: int, email: bool, lookback: int) -> None:
    """Execute end-to-end pipeline."""
    configure_logging(settings.output_dir)
    db.init_db()

    run_universe = (universe or settings.universe).upper()
    logger.info("Fetching universe %s", run_universe)
    tickers = yahoo.get_universe(run_universe)
    if settings.max_tickers:
        tickers = tickers[: settings.max_tickers]
    logger.info("Universe size after limits: %d", len(tickers))

    end_date = dates.today()
    start_date = end_date - timedelta(days=lookback)

    logger.info("Fetching price history")
    price_data = yahoo.fetch_price_history(tickers, start_date, end_date)
    db.cache_prices(price_data)

    logger.info("Fetching fundamentals and analyst data")
    fundamentals = {ticker: yahoo.fetch_fundamentals(ticker) for ticker in tickers}
    analyst_data = {ticker: yahoo.fetch_analyst_data(ticker) for ticker in tickers}
    sentiment_scores = news.fetch_sentiment(tickers, settings.news_api_key)

    logger.info("Computing features")
    feature_vectors = features_mod.compute_features(price_data, fundamentals, analyst_data, sentiment_scores)

    existing_weights = db.load_weights() or scorer.DEFAULT_WEIGHTS
    logger.info("Scoring %d feature vectors", len(feature_vectors))
    suggestions = scorer.score_features(feature_vectors, existing_weights)[:top_n]

    output_dir = settings.output_dir / end_date.isoformat()
    markdown_path = render_markdown.render_markdown(suggestions, end_date, output_dir, run_universe, len(feature_vectors))
    pdf_path = render_pdf.render_pdf(markdown_path, suggestions, output_dir)

    shortlist_path = output_dir / "shortlist.csv"
    pd.DataFrame([
        {
            "rank": s.rank,
            "ticker": s.ticker,
            "score": s.score,
            **(s.features.model_dump() if s.features else {}),
        }
        for s in suggestions
    ]).to_csv(shortlist_path, index=False)

    run_id = db.record_run(run_universe, {"top": top_n, "lookback": lookback}, existing_weights)
    db.save_suggestions(run_id, suggestions)

    if email:
        subject = f"Daily Stock Research Digest – {end_date.isoformat()}"
        emailer.send_email(subject, markdown_path.read_text(encoding="utf-8"), [pdf_path, markdown_path, shortlist_path])
    logger.info("Run completed. Outputs saved in %s", output_dir)


@cli.command()
@click.option("--date", "report_date", type=click.DateTime(formats=["%Y-%m-%d"]), required=True)
def report(report_date: datetime) -> None:
    """Regenerate report for a previous date using stored data."""
    configure_logging(settings.output_dir)
    db.init_db()
    target = report_date.date()
    logger.info("Generating report for %s", target)

    with db.get_connection() as conn:
        df = pd.read_sql_query(
            """
            SELECT suggestions.*, runs.universe
            FROM suggestions
            JOIN runs ON runs.id = suggestions.run_id
            WHERE date(runs.run_timestamp) = ?
            ORDER BY rank ASC
            """,
            conn,
            params=(target.isoformat(),),
        )
    if df.empty:
        logger.error("No run data found for %s", target)
        raise SystemExit(1)

    suggestions: list[Suggestion] = []
    for _, row in df.iterrows():
        features = FeatureVector.model_validate(json.loads(row["features_json"])) if row["features_json"] else None
        suggestions.append(
            Suggestion(
                ticker=row["ticker"],
                score=row["score"],
                rank=row["rank"],
                price_close=row.get("price_close"),
                volume=row.get("volume"),
                features=features,
            )
        )
    universe = df["universe"].iloc[0]
    output_dir = settings.output_dir / target.isoformat()
    markdown_path = render_markdown.render_markdown(suggestions, target, output_dir, universe, len(suggestions))
    render_pdf.render_pdf(markdown_path, suggestions, output_dir)
    logger.info("Report regenerated at %s", output_dir)


@cli.command()
def relearn() -> None:
    """Recalculate feature weights based on history."""
    configure_logging(settings.output_dir)
    db.init_db()
    new_weights = learn.relearn_weights()
    if new_weights:
        logger.info("Updated weights: %s", new_weights)
    else:
        logger.info("Weights unchanged.")


@cli.command()
@click.option("--days", default=120, type=int)
def backtest(days: int) -> None:
    """Simple backtest using stored suggestions and random returns placeholder."""
    configure_logging(settings.output_dir)
    db.init_db()
    history = db.load_recent_suggestions(days)
    if history.empty:
        logger.error("No suggestions available for backtest")
        raise SystemExit(1)

    simulated_returns = pd.Series(np.random.normal(0, 0.01, len(history)))
    mean_return = float(simulated_returns.mean())
    win_rate = float((simulated_returns > 0).mean())
    result = BacktestResult(mean_return=mean_return, win_rate=win_rate, observations=len(history))
    click.echo(json.dumps(result.dict(), indent=2))


if __name__ == "__main__":
    cli()
