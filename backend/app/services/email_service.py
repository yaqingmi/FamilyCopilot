from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("familycopilot.email")

SUBJECTS = {
    "verify": "FamilyCopilot 邮箱验证码",
    "reset": "FamilyCopilot 密码重置码",
}

BODIES = {
    "verify": "欢迎注册 FamilyCopilot！你的邮箱验证码是：{code}（30 分钟内有效）。",
    "reset": "你正在重置 FamilyCopilot 密码。验证码是：{code}（30 分钟内有效）。如非本人操作请忽略。",
}


def send_code_email(to_email: str, purpose: str, code: str) -> None:
    """发送验证码邮件。

    未配置 SMTP 时仅记录日志（开发模式），并由调用方决定是否在响应中返回验证码。
    """
    subject = SUBJECTS.get(purpose, "FamilyCopilot 验证码")
    body = BODIES.get(purpose, "你的验证码是：{code}").format(code=code)

    if not settings.smtp_configured:
        logger.warning("[DEV] 未配置 SMTP，验证码邮件未真正发送 -> %s (%s): %s", to_email, purpose, code)
        return

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg.set_content(body)

        # 端口 465 使用 SSL 直连；其余端口（如 587）使用 STARTTLS。
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                if settings.smtp_user:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                if settings.smtp_use_tls:
                    server.starttls()
                if settings.smtp_user:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
        logger.info("验证码邮件已发送 -> %s (%s)", to_email, purpose)
    except Exception as exc:  # noqa: BLE001 — 邮件失败不应阻断主流程
        logger.error("发送验证码邮件失败 -> %s: %s", to_email, exc)

