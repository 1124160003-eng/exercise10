"""Decorator autentikasi untuk dua jenis client.

1. admin_required          → WEB ADMIN, memakai header X-API-Key.
2. firebase_user_required  → APLIKASI FLUTTER, memakai header
                             Authorization: Bearer <Firebase ID Token>.

Token Firebase diverifikasi tanda tangan, masa berlaku, dan project-nya
sehingga user tidak bisa mengaku sebagai orang lain.
"""
import hmac
from functools import wraps

from flask import current_app, g, request
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from . import push
from .db import fetch_one
from .responses import failure

_google_request = google_requests.Request()


def admin_required(view):
    """Wajib header X-API-Key yang cocok dengan ADMIN_API_KEY di .env."""

    @wraps(view)
    def guard(*args, **kwargs):
        expected = current_app.config.get("ADMIN_API_KEY", "")
        if not expected:
            return failure("ADMIN_API_KEY belum diisi pada file .env", 500)

        provided = request.headers.get("X-API-Key", "")
        if not hmac.compare_digest(provided, expected):
            return failure("API key tidak valid (header X-API-Key)", 401)
        return view(*args, **kwargs)

    return guard


def firebase_user_required(view):
    """Setelah lolos, tersedia:

    g.claims  → isi token (sub/uid, email, name, picture, ...)
    g.account → baris tabel users, atau None jika belum pernah login.
    """

    @wraps(view)
    def guard(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme != "Bearer" or not token.strip():
            return failure("Header Authorization: Bearer <token> wajib dikirim", 401)

        try:
            claims = id_token.verify_firebase_token(
                token.strip(),
                _google_request,
                audience=push.project_id(),
                clock_skew_in_seconds=10,
            )
        except Exception as exc:  # token palsu, kedaluwarsa, atau beda project
            return failure(f"Firebase ID token tidak valid: {exc}", 401)

        g.claims = claims
        g.account = fetch_one(
            "SELECT * FROM users WHERE firebase_uid = %s",
            (claims["sub"],),
        )
        if g.account is not None and not g.account["is_active"]:
            return failure("Akun dinonaktifkan oleh admin", 403)
        return view(*args, **kwargs)

    return guard
