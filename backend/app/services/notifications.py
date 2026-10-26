"""In-app notifications always work; configured email is a best-effort add-on."""
from email.message import EmailMessage
import smtplib
import ssl
from datetime import datetime, timezone

from flask import current_app



def now():
    return datetime.now(timezone.utc)


def send_email(recipient, subject, body):
    config = current_app.config
    host, username, password = config.get("SMTP_HOST"), config.get("SMTP_USER"), config.get("SMTP_PASSWORD")
    sender = config.get("MAIL_FROM") or username
    if not all((host, username, password, sender)):
        return False
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject[:150]
    message.set_content(body[:4000])
    try:
        port = config.get("SMTP_PORT", 587)
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=10, context=ssl.create_default_context()) as server:
                server.login(username, password)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.ehlo()
                server.starttls(context=ssl.create_default_context())
                server.ehlo()
                server.login(username, password)
                server.send_message(message)
        return True
    except (OSError, smtplib.SMTPException) as exc:
        current_app.logger.warning("Notification email delivery failed (%s)", type(exc).__name__)
        return False


def create_notification(db, user_id, title, message, kind="general"):
    doc = {"user_id": user_id, "title": title, "message": message, "type": kind,
           "is_read": False, "created_at": now()}
    result = db.notifications.insert_one(doc)
    user = db.users.find_one({"_id": user_id}, {"email": 1})
    if user and user.get("email"):
        send_email(user["email"], title, message)
    return result.inserted_id
