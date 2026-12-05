"""Klien Firebase Cloud Messaging (HTTP v1).

Alur:
  1. Service account dipakai untuk memperoleh access token OAuth 2.0.
  2. Pesan dikirim ke
     https://fcm.googleapis.com/v1/projects/{project_id}/messages:send
"""
import json
from pathlib import Path

import requests
from google.auth.transport.requests import Request
from google.oauth2 import service_account

from .config import Settings

FCM_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
ANDROID_CHANNEL = "high_importance_channel"  # harus sama dengan aplikasi Flutter

_credentials = None


def _load_credentials():
    global _credentials
    if _credentials is None:
        path = Path(Settings.SERVICE_ACCOUNT_FILE)
        if not path.is_file():
            raise RuntimeError(
                "service-account.json tidak ditemukan. Letakkan di folder "
                "notification_app/, folder notification_sender/, atau isi "
                "SERVICE_ACCOUNT_FILE pada .env"
            )
        _credentials = service_account.Credentials.from_service_account_file(
            str(path), scopes=[FCM_SCOPE]
        )
    return _credentials


def project_id() -> str:
    return _load_credentials().project_id


def _access_token() -> str:
    credentials = _load_credentials()
    if not credentials.valid:
        credentials.refresh(Request())
    return credentials.token


def compose(
    destination: str,
    value: str,
    title: str,
    body: str,
    image: str | None = None,
    payload: dict | None = None,
) -> dict:
    """Bentuk pesan FCM. destination = "token" atau "topic"."""
    message = {
        destination: value,
        "notification": {"title": title, "body": body},
        "android": {
            "priority": "high",
            "notification": {"channel_id": ANDROID_CHANNEL},
        },
    }
    if image:
        message["notification"]["image"] = image
    if payload:
        # FCM mewajibkan seluruh nilai pada "data" berupa string.
        message["data"] = {str(key): str(val) for key, val in payload.items()}
    return message


def deliver(message: dict) -> tuple[int, dict]:
    """Kirim satu pesan. Hasilnya (status_code, body)."""
    response = requests.post(
        f"https://fcm.googleapis.com/v1/projects/{project_id()}/messages:send",
        headers={
            "Authorization": f"Bearer {_access_token()}",
            "Content-Type": "application/json; charset=utf-8",
        },
        data=json.dumps({"message": message}),
        timeout=30,
    )
    try:
        body = response.json()
    except ValueError:
        body = {"raw": response.text}
    return response.status_code, body


def token_is_invalid(status: int, body: dict) -> bool:
    """True jika token sudah tidak bisa dipakai lagi."""
    if status == 404:
        return True
    text = json.dumps(body)
    return "UNREGISTERED" in text or "not a valid FCM registration token" in text
