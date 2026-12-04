import asyncio
import smtplib
from email.message import EmailMessage

from master_booksy.config import settings
from master_booksy.domain.entities.appointment import Appointment


class SmtpEmailSender:
    """Send notification emails using an SMTP server."""

    async def send_reminder(
        self,
        recipient_email: str,
        client_name: str,
        appointment: Appointment,
    ) -> None:
        """Send an appointment reminder email."""

        if not settings.smtp_username or not settings.smtp_password:
            raise ValueError("SMTP credentials are not configured.")

        if not settings.smtp_from_email:
            raise ValueError("SMTP sender email is not configured.")

        message = EmailMessage()
        message["Subject"] = "Reminder: your upcoming appointment"
        message["From"] = settings.smtp_from_email
        message["To"] = recipient_email

        message.set_content(
            f"Hello, {client_name}!\n\n"
            "This is a reminder about your upcoming appointment.\n\n"
            f"Date and time: {appointment.starts_at:%d.%m.%Y %H:%M}\n"
            f"End time: {appointment.ends_at:%H:%M}\n\n"
            "We look forward to seeing you!\n\n"
            "Best regards,\n"
            "Master Booksy"
        )

        await asyncio.to_thread(self._send_message, message)

    @staticmethod
    def _send_message(message: EmailMessage) -> None:
        """Send an email synchronously in a worker thread."""

        username = settings.smtp_username
        password = settings.smtp_password

        if not username or not password:
            raise ValueError("SMTP credentials are not configured.")

        with smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=30,
        ) as server:
            if settings.smtp_use_tls:
                server.starttls()

            server.login(username, password)
            server.send_message(message)
