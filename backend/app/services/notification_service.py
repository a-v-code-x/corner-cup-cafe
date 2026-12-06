import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings
from app.database.models import ContactMessage, Reservation

logger = logging.getLogger("corner_cup.notifications")


def _send_email_safe(subject: str, body: str) -> None:
    """Send an optional owner notification email without ever interrupting customer UX."""
    settings = get_settings()
    if not settings.NOTIFICATION_ENABLED or not settings.SMTP_HOST:
        logger.info("Notification (email disabled): %s", subject)
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_USER or settings.OWNER_NOTIFICATION_EMAIL
    msg["To"] = settings.OWNER_NOTIFICATION_EMAIL
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=8) as server:
            server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception:
        logger.warning("Owner notification email failed to send for subject=%s", subject)


def notify_new_reservation(reservation: Reservation) -> None:
    subject = f"New Reservation Request (#{reservation.id}) — {reservation.customer_name}"
    body = (
        f"Customer: {reservation.customer_name}\n"
        f"Phone: {reservation.phone}\n"
        f"Date: {reservation.reservation_date}\n"
        f"Time: {reservation.reservation_time}\n"
        f"Guests: {reservation.guest_count}\n"
        f"Status: {reservation.status}\n"
    )
    _send_email_safe(subject, body)


def notify_new_message(contact: ContactMessage) -> None:
    subject = f"New Contact Enquiry (#{contact.id}) — {contact.name}"
    body = (
        f"From: {contact.name}\n"
        f"Email: {contact.email or 'N/A'}\n"
        f"Phone: {contact.phone or 'N/A'}\n"
        f"Message:\n{contact.message}\n"
    )
    _send_email_safe(subject, body)
