import base64
import mimetypes
import os
import random
import time
from email.message import EmailMessage
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
MAX_ATTACHMENT_SIZE = 25 * 1024 * 1024  # 25 MB


def get_gmail_service():
    """OAuth2 认证并返回 Gmail API service 对象。"""
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists("credentials.json"):
                raise FileNotFoundError(
                    "未找到 credentials.json。"
                    "请从 Google Cloud Console 下载并放入项目根目录。"
                )
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
        os.chmod("token.json", 0o600)

    return build("gmail", "v1", credentials=creds)


def _build_mime_message(to: str, subject: str, body: str, attachments: list[str] | None, sender: str):
    """构建 MIME 消息，支持纯文本正文和附件。"""
    if attachments:
        msg = MIMEMultipart()
        msg["To"] = to
        msg["From"] = sender
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain", "utf-8"))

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
    else:
        msg = EmailMessage()
        msg.set_content(body)
        msg["To"] = to
        msg["From"] = sender
        msg["Subject"] = subject

    return msg


def send_email(
    service,
    to: str,
    subject: str,
    body: str,
    attachments: list[str] | None = None,
    sender: str = "me",
) -> str:
    """发送单封邮件，返回 message id。"""
    msg = _build_mime_message(to, subject, body, attachments, sender)
    encoded = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    body_payload = {"raw": encoded}
    sent = (
        service.users().messages().send(userId="me", body=body_payload).execute()
    )
    return sent["id"]


def send_with_backoff(
    service,
    to: str,
    subject: str,
    body: str,
    attachments: list[str] | None = None,
    sender: str = "me",
    max_retries: int = 3,
) -> dict:
    """带指数退避重试的发送。返回 {"success": bool, "message_id": str|None, "error": str|None}。"""
    for attempt in range(max_retries + 1):
        try:
            mid = send_email(service, to, subject, body, attachments, sender)
            return {"success": True, "message_id": mid, "error": None}
        except HttpError as e:
            code = e.resp.status
            if code in (429, 500, 502, 503, 504) and attempt < max_retries:
                sleep_seconds = (2 ** attempt) + random.uniform(0, 1)
                time.sleep(sleep_seconds)
                continue
            return {"success": False, "message_id": None, "error": str(e)}
        except Exception as e:
            return {"success": False, "message_id": None, "error": str(e)}
    return {"success": False, "message_id": None, "error": "超过最大重试次数"}
