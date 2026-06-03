from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from tenacity import retry, stop_after_attempt, wait_exponential


LOGGER = logging.getLogger(__name__)


class GmailSender:
    def __init__(self, email_address: str, email_password: str) -> None:
        self.email_address = email_address
        self.email_password = email_password

    def validate(self) -> None:
        if not self.email_address or not self.email_password:
            raise RuntimeError(
                "EMAIL_ADDRESS and EMAIL_PASSWORD must be set. For Gmail, use an app password."
            )

    @retry(wait=wait_exponential(multiplier=1, min=2, max=30), stop=stop_after_attempt(3))
    def send(self, recipient: str, subject: str, body: str) -> None:
        self.validate()
        message = EmailMessage()
        message["From"] = self.email_address
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
            smtp.login(self.email_address, self.email_password)
            smtp.send_message(message)
        LOGGER.info("Delivered report to %s", recipient)
