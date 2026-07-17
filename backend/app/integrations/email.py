"""Email delivery — mock logs, live uses SMTP or Resend."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

import httpx

from app.config import Settings, get_settings
from app.integrations.registry import IntegrationResult, integrations_mock

logger = logging.getLogger("agentguard.integrations.email")


class EmailProvider(Protocol):
    async def send(self, *, to: str, subject: str, body: str) -> IntegrationResult: ...


class MockEmailProvider:
    async def send(self, *, to: str, subject: str, body: str) -> IntegrationResult:
        logger.info("[mock-email] to=%s subject=%s body=%s", to, subject, body[:200])
        return IntegrationResult(
            ok=True,
            mock=True,
            provider="mock",
            message=f"Mock email logged for {to}",
            data={"to": to, "subject": subject},
        )


class SmtpEmailProvider:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def send(self, *, to: str, subject: str, body: str) -> IntegrationResult:
        s = self.settings
        if not s.smtp_host:
            return IntegrationResult(
                ok=False,
                mock=False,
                provider="smtp",
                message="SMTP not configured. Set AGENTGUARD_SMTP_HOST.",
            )
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = s.smtp_from or s.smtp_user or "noreply@agentguard.dev"
        msg["To"] = to
        msg.set_content(body)
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10) as server:
                if s.smtp_use_tls:
                    server.starttls()
                if s.smtp_user and s.smtp_password:
                    server.login(s.smtp_user, s.smtp_password)
                server.send_message(msg)
        except smtplib.SMTPException as exc:
            logger.exception("SMTP send failed")
            return IntegrationResult(ok=False, mock=False, provider="smtp", message=str(exc))
        return IntegrationResult(
            ok=True,
            mock=False,
            provider="smtp",
            message=f"Email sent to {to}",
            data={"to": to},
        )


class ResendEmailProvider:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def send(self, *, to: str, subject: str, body: str) -> IntegrationResult:
        if not self.settings.resend_api_key:
            return IntegrationResult(
                ok=False,
                mock=False,
                provider="resend",
                message="Resend not configured. Set AGENTGUARD_RESEND_API_KEY.",
            )
        payload = {
            "from": self.settings.smtp_from or "AgentGuard <onboarding@agentguard.dev>",
            "to": [to],
            "subject": subject,
            "text": body,
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    "https://api.resend.com/emails",
                    headers={"Authorization": f"Bearer {self.settings.resend_api_key}"},
                    json=payload,
                )
            if resp.status_code >= 400:
                return IntegrationResult(
                    ok=False,
                    mock=False,
                    provider="resend",
                    message=f"Resend error {resp.status_code}: {resp.text}",
                )
        except httpx.HTTPError as exc:
            return IntegrationResult(ok=False, mock=False, provider="resend", message=str(exc))
        return IntegrationResult(
            ok=True,
            mock=False,
            provider="resend",
            message=f"Email sent to {to}",
            data={"to": to},
        )


def get_email_provider(settings: Settings | None = None) -> EmailProvider:
    s = settings or get_settings()
    if integrations_mock(s):
        return MockEmailProvider()
    if s.resend_api_key:
        return ResendEmailProvider(s)
    return SmtpEmailProvider(s)
