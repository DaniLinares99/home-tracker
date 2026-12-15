"""Transactional email delivery via Resend API for 6-digit OTP verification."""

from __future__ import annotations

import logging

import httpx

from src.config import Settings

logger = logging.getLogger("hometracker")

RESEND_API_URL = "https://api.resend.com/emails"


def send_verification_otp_email(
    to_email: str,
    code: str,
    lang: str,
    settings: Settings,
) -> bool:
    """Send a 6-digit verification OTP email via Resend. Returns True on success."""
    if not settings.resend_enabled:
        return False

    if lang == "en":
        subject = f"Your HomeTracker verification code: {code}"
        html_body = (
            '<div style="font-family:-apple-system,BlinkMacSystemFont,Inter,sans-serif;'
            'background:#0B1120;color:#F8FAFC;padding:28px;border-radius:14px;max-width:480px;">'
            '<h2 style="margin:0 0 12px;color:#34D399;">HomeTracker</h2>'
            '<p style="color:#94A3B8;margin:0 0 18px;">Use this 6-digit code to verify your '
            "email address (valid for 15 minutes):</p>"
            f'<div style="font-size:32px;font-weight:800;letter-spacing:8px;padding:16px;'
            f'background:#111827;border:1px solid #10B981;border-radius:10px;text-align:center;">'
            f"{code}</div>"
            '<p style="color:#64748B;font-size:12px;margin-top:18px;">If you did not request this '
            "code, you can safely ignore this email.</p></div>"
        )
    else:
        subject = f"Tu código de verificación de HomeTracker: {code}"
        html_body = (
            '<div style="font-family:-apple-system,BlinkMacSystemFont,Inter,sans-serif;'
            'background:#0B1120;color:#F8FAFC;padding:28px;border-radius:14px;max-width:480px;">'
            '<h2 style="margin:0 0 12px;color:#34D399;">HomeTracker</h2>'
            '<p style="color:#94A3B8;margin:0 0 18px;">Introduce este código de 6 dígitos para '
            "confirmar tu correo electrónico (válido durante 15 minutos):</p>"
            f'<div style="font-size:32px;font-weight:800;letter-spacing:8px;padding:16px;'
            f'background:#111827;border:1px solid #10B981;border-radius:10px;text-align:center;">'
            f"{code}</div>"
            '<p style="color:#64748B;font-size:12px;margin-top:18px;">Si no solicitaste este '
            "código, puedes ignorar este correo.</p></div>"
        )

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                RESEND_API_URL,
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": settings.email_from,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_body,
                },
            )
            resp.raise_for_status()
            return True
    except Exception as exc:
        logger.warning("Resend OTP email delivery failed: %s", type(exc).__name__)
        return False


def send_password_reset_otp_email(
    to_email: str,
    code: str,
    lang: str,
    settings: Settings,
) -> bool:
    """Send a 6-digit password reset OTP email via Resend. Returns True on success."""
    if not settings.resend_enabled:
        return False

    if lang == "en":
        subject = f"Reset your HomeTracker password: {code}"
        html_body = (
            '<div style="font-family:-apple-system,BlinkMacSystemFont,Inter,sans-serif;'
            'background:#0B1120;color:#F8FAFC;padding:28px;border-radius:14px;max-width:480px;">'
            '<h2 style="margin:0 0 12px;color:#34D399;">HomeTracker — Password Reset</h2>'
            '<p style="color:#94A3B8;margin:0 0 18px;">Use this 6-digit code to set a new '
            "password (valid for 15 minutes):</p>"
            f'<div style="font-size:32px;font-weight:800;letter-spacing:8px;padding:16px;'
            f'background:#111827;border:1px solid #10B981;border-radius:10px;text-align:center;">'
            f"{code}</div>"
            '<p style="color:#64748B;font-size:12px;margin-top:18px;">If you did not request a '
            "password reset, you can safely ignore this email.</p></div>"
        )
    else:
        subject = f"Código para restablecer tu contraseña de HomeTracker: {code}"
        html_body = (
            '<div style="font-family:-apple-system,BlinkMacSystemFont,Inter,sans-serif;'
            'background:#0B1120;color:#F8FAFC;padding:28px;border-radius:14px;max-width:480px;">'
            '<h2 style="margin:0 0 12px;color:#34D399;">HomeTracker — Restablecer contraseña</h2>'
            '<p style="color:#94A3B8;margin:0 0 18px;">Introduce este código de 6 dígitos para '
            "crear una nueva contraseña (válido durante 15 minutos):</p>"
            f'<div style="font-size:32px;font-weight:800;letter-spacing:8px;padding:16px;'
            f'background:#111827;border:1px solid #10B981;border-radius:10px;text-align:center;">'
            f"{code}</div>"
            '<p style="color:#64748B;font-size:12px;margin-top:18px;">Si no solicitaste '
            "restablecer tu contraseña, puedes ignorar este correo.</p></div>"
        )

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                RESEND_API_URL,
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": settings.email_from,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_body,
                },
            )
            resp.raise_for_status()
            return True
    except Exception as exc:
        logger.warning("Resend password reset email failed: %s", type(exc).__name__)
        return False
