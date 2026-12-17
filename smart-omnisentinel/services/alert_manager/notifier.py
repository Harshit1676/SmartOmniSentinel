"""
services/alert_manager/notifier.py
----------------------------------
Handles dispatching real SMS and Email notifications using Twilio and SMTP.
If credentials are not provided, it falls back to a simulated "Mock Mode"
to allow demonstrations without API keys.
"""

from __future__ import annotations

import logging
from typing import Optional
from smtplib import SMTP, SMTP_SSL
import ssl
from email.message import EmailMessage

from core.config import get_settings
from db.models.incident import Incident

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self):
        self.settings = get_settings()

    def email_content(self, incident: Incident) -> dict[str, str]:
        camera = incident.camera.name if incident.camera else "Unknown camera"
        recorded = camera in {"Class Demo", "Recorded Sample", "Demo Playback", "Local Video"}
        prefix = "[Recorded footage] " if recorded else ""
        return {
            "su": f"{prefix}Possible fight detected - {camera}",
            "body": (
                "SmartOmniSentinel flagged a possible fight. Please review the footage.\n"
                f"Source: {camera}\nConfidence: {incident.confidence_at_alert:.1%}\n"
                f"Time: {incident.detected_at:%Y-%m-%d %H:%M:%S} UTC\nIncident: {incident.id}"
            ),
        }

    def dispatch_emergency_alert(self, incident: Incident) -> dict[str, str]:
        content = self.email_content(incident)
        return {"Email": self._send_email(content["su"], content["body"])}

    def _send_telegram(self, message: str) -> str:
        cfg = self.settings.notifications
        if not cfg.telegram_enabled or not cfg.telegram_bot_token or not cfg.telegram_chat_id:
            return "not configured"
        import httpx
        try:
            response = httpx.post(
                f"https://api.telegram.org/bot{cfg.telegram_bot_token}/sendMessage",
                json={"chat_id": cfg.telegram_chat_id, "text": message[:4096]},
                timeout=10,
            )
            if response.is_success and response.json().get("ok"):
                return "accepted"
        except (httpx.HTTPError, ValueError):
            pass
        return "failed"

    def _send_sms(self, message: str) -> str:
        sid = self.settings.notifications.twilio_account_sid
        token = self.settings.notifications.twilio_auth_token
        from_num = self.settings.notifications.twilio_from_number
        to_numbers = self.settings.notifications.twilio_to_numbers
        
        # Determine the target number (use the first one in the list or a default mock one)
        to_num = to_numbers[0] if to_numbers else "+15551111111"

        if not self.settings.notifications.twilio_enabled or not sid or sid == "YOUR_TWILIO_SID" or not to_numbers:
            logger.info(f"[MOCK SMS] Would send to {to_num}: {message}")
            return "not configured"

        try:
            from twilio.rest import Client
            client = Client(sid, token)
            msg = client.messages.create(
                body=message,
                from_=from_num,
                to=to_num
            )
            logger.info(f"Twilio SMS sent successfully! SID: {msg.sid}")
            return "accepted"
        except ImportError:
            logger.error("Twilio package not installed. Run: pip install twilio")
        except Exception as e:
            logger.error(f"Failed to send Twilio SMS: {e}")

        return "failed"

    def _send_email(self, subject: str, body: str) -> str:
        smtp_server = self.settings.notifications.smtp_host
        smtp_port = self.settings.notifications.smtp_port
        smtp_user = self.settings.notifications.smtp_user
        smtp_pass = self.settings.notifications.smtp_password
        to_emails = self.settings.notifications.alert_recipients
        to_email = to_emails[0] if to_emails else "security@demo.com"

        if not smtp_server or not smtp_user or not smtp_pass or smtp_server == "smtp.example.com" or not to_emails:
            logger.info(f"[MOCK EMAIL] Would send to {to_email}: Subject: {subject}")
            return "not configured"

        try:
            msg = EmailMessage()
            msg.set_content(body)
            msg["Subject"] = subject
            msg["From"] = smtp_user
            msg["To"] = to_email

            context = ssl.create_default_context()
            if smtp_port == 465:
                connection = SMTP_SSL(smtp_server, smtp_port, timeout=10, context=context)
            else:
                connection = SMTP(smtp_server, smtp_port, timeout=10)
            with connection as server:
                if smtp_port != 465:
                    server.starttls(context=context)
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            return "accepted"
        except Exception as e:
            logger.error(f"Failed to send Email: {e}")
        return "failed"
