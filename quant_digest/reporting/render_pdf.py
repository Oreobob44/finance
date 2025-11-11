"""PDF rendering from Markdown summary using reportlab."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from quant_digest.storage.schemas import Suggestion


def render_pdf(markdown_path: Path, suggestions: Iterable[Suggestion], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / "digest.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
    styles = getSampleStyleSheet()
    story: list = []

    summary_text = markdown_path.read_text(encoding="utf-8").split("## Top Suggestions", 1)[0]
    for paragraph in summary_text.strip().split("\n\n"):
        story.append(Paragraph(paragraph.replace("\n", "<br/>"), styles["Normal"]))
        story.append(Spacer(1, 12))

    table_data = [
        [
            "Rank",
            "Ticker",
            "Score",
            "1D Mom",
            "5D Mom",
            "Vol Surge",
            "Trend",
            "Analyst Mean",
            "Target Upside",
            "Valuation",
            "Risk Inv Vol",
            "Sentiment",
        ]
    ]
    for suggestion in suggestions:
        f = suggestion.features
        table_data.append(
            [
                suggestion.rank,
                suggestion.ticker,
                f"{suggestion.score:.3f}",
                _fmt(f, "momentum_1d"),
                _fmt(f, "momentum_5d"),
                _fmt(f, "volume_surge"),
                _fmt(f, "trend_regime"),
                _fmt(f, "analyst_mean"),
                _fmt(f, "target_upside_pct"),
                _fmt(f, "valuation_tilt"),
                _fmt(f, "risk_inverse_vol"),
                _fmt(f, "news_sentiment"),
            ]
        )

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]
        )
    )
    story.append(table)
    doc.build(story)
    return pdf_path


def _fmt(feature, key: str) -> str:
    if not feature:
        return "—"
    value = getattr(feature, key, None)
    if value is None:
        return "—"
    return f"{value:.2f}"
