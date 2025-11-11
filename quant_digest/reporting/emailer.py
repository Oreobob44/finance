"""SMTP email sender for reports."""
from __future__ import annotations

import mimetypes
import smtplib
from email.message import EmailMessage
from pathlib import Path

from quant_digest.config import settings
from quant_digest.utils.log import get_logger

logger = get_logger(__name__)


def send_email(subject: str, body: str, attachments: list[Path]) -> None:
    if not settings.report_to_email:
        logger.warning("No REPORT_TO_EMAIL configured; skipping email send.")
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_username or settings.report_to_email
    msg["To"] = settings.report_to_email
    msg.set_content(body)

    for attachment in attachments:
        ctype, _ = mimetypes.guess_type(str(attachment))
        maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
        msg.add_attachment(
            attachment.read_bytes(),
            maintype=maintype,
            subtype=subtype,
            filename=attachment.name,
        )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        smtp.starttls()
        if settings.smtp_username and settings.smtp_password:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(msg)
        logger.info("Report email sent to %s", settings.report_to_email)
