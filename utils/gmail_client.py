import mimetypes
import random
import smtplib
import ssl
import time
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

MAX_ATTACHMENT_SIZE = 25 * 1024 * 1024  # 25 MB

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def _build_mime_message(
    to: str,
    subject: str,
    body: str,
    attachments: list[str] | None,
    sender: str,
):
    """构建 MIME 消息，支持纯文本正文和附件。"""
    msg = MIMEMultipart()
    msg["To"] = to
    msg["From"] = sender
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    if attachments:
        for filepath in attachments:
            path = Path(filepath)
            if not path.exists():
                raise FileNotFoundError(f"附件不存在: {filepath}")
            size = path.stat().st_size
            if size > MAX_ATTACHMENT_SIZE:
                raise ValueError(f"附件超过 25MB 限制: {filepath}")

            mime_type, _ = mimetypes.guess_type(str(path))
            mime_type = mime_type or "application/octet-stream"
            parts = mime_type.split("/", 1)
            sub_type = parts[1] if len(parts) == 2 else "octet-stream"

            with open(path, "rb") as f:
                data = f.read()

            part = MIMEApplication(data, _subtype=sub_type)
            part.add_header("Content-Disposition", "attachment", filename=path.name)
            msg.attach(part)

    return msg


def send_email(
    sender_email: str,
    app_password: str,
    to: str,
    subject: str,
    body: str,
    attachments: list[str] | None = None,
) -> None:
    """通过 Gmail SMTP 发送单封邮件。"""
    msg = _build_mime_message(to, subject, body, attachments, sender_email)
    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls(context=context)
        server.login(sender_email, app_password)
        server.send_message(msg)


def send_with_backoff(
    sender_email: str,
    app_password: str,
    to: str,
    subject: str,
    body: str,
    attachments: list[str] | None = None,
    max_retries: int = 3,
) -> dict:
    """带指数退避重试的发送。返回 {"success": bool, "message_id": str|None, "error": str|None}。"""
    for attempt in range(max_retries + 1):
        try:
            send_email(sender_email, app_password, to, subject, body, attachments)
            return {"success": True, "message_id": None, "error": None}
        except Exception as e:
            if attempt < max_retries:
                sleep_seconds = (2 ** attempt) + random.uniform(0, 1)
                time.sleep(sleep_seconds)
                continue
            return {"success": False, "message_id": None, "error": str(e)}
    return {"success": False, "message_id": None, "error": "超过最大重试次数"}
