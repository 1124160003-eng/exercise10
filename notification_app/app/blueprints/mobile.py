"""Endpoint JSON untuk APLIKASI FLUTTER (/api/me/...).

Semua endpoint wajib header:
    Authorization: Bearer <Firebase ID Token>

User hanya bisa mengakses data miliknya sendiri ("me").

| Method | Endpoint                                  | Fungsi                        |
|--------|-------------------------------------------|-------------------------------|
| POST   | /api/me/login                             | daftar / catat login          |
| GET    | /api/me                                   | lihat profil sendiri          |
| PUT    | /api/me                                   | ubah profil sendiri           |
| POST   | /api/me/devices                           | daftarkan FCM token HP        |
| DELETE | /api/me/devices/<fcm_token>               | hapus FCM token saat logout   |
| GET    | /api/me/notifications                     | kotak masuk notifikasi        |
| PATCH  | /api/me/notifications/<id>/read           | tandai satu sudah dibaca      |
| PATCH  | /api/me/notifications/read-all            | tandai semua sudah dibaca     |
"""
from flask import Blueprint, g, request
from pymysql.err import IntegrityError

from ..db import fetch_all, fetch_one, mutate
from ..responses import failure, success
from ..security import firebase_user_required
from ..serializers import serialize_notification, serialize_user
from ..services.accounts import USER_COLUMNS
from ..validators import sanitize_profile, update_statement

mobile_bp = Blueprint("mobile", __name__, url_prefix="/api/me")

_USER_SELECT = ", ".join(USER_COLUMNS)


def _not_registered():
    return failure(
        "User belum terdaftar. Panggil POST /api/me/login terlebih dahulu.",
        404,
    )


def _current_profile() -> dict | None:
    return serialize_user(
        fetch_one(
            f"SELECT {_USER_SELECT} FROM users WHERE id = %s",
            (g.account["id"],),
        )
    )


# ------------------------------------------------------------- PROFIL
@mobile_bp.post("/login")
@firebase_user_required
def login():
    """Dipanggil aplikasi setelah user berhasil login di Firebase.

    Jika belum ada di MySQL → INSERT (201), jika sudah ada → UPDATE (200).
    """
    claims = g.claims
    uid = claims["sub"]
    email = claims.get("email", "")
    name = claims.get("name")
    picture = claims.get("picture")

    if g.account is None:
        mutate(
            "INSERT INTO users (firebase_uid, email, name, photo_url, last_login_at) "
            "VALUES (%s, %s, %s, %s, NOW())",
            (uid, email, name, picture),
        )
        status, message = 201, "User baru terdaftar"
    else:
        # Nama/foto dari Firebase hanya dipakai bila di MySQL masih kosong.
        mutate(
            "UPDATE users SET email = %s, name = COALESCE(name, %s), "
            "photo_url = COALESCE(photo_url, %s), last_login_at = NOW() "
            "WHERE firebase_uid = %s",
            (email, name, picture, uid),
        )
        status, message = 200, "Login tercatat"

    user = serialize_user(
        fetch_one(
            f"SELECT {_USER_SELECT} FROM users WHERE firebase_uid = %s",
            (uid,),
        )
    )
    return success(user, message, status)


@mobile_bp.get("")
@firebase_user_required
def get_profile():
    if g.account is None:
        return _not_registered()
    return success(_current_profile())


@mobile_bp.put("")
@firebase_user_required
def update_profile():
    if g.account is None:
        return _not_registered()

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return failure("Body harus JSON object", 400)

    values, errors = sanitize_profile(body)
    if errors:
        return failure("Data tidak valid", 422, errors)
    if not values:
        return failure("Tidak ada field yang diubah", 400)

    try:
        mutate(
            update_statement("users", values, "id = %s"),
            (*values.values(), g.account["id"]),
        )
    except IntegrityError:
        return failure("NIM sudah dipakai user lain", 409, {"nim": "NIM sudah terdaftar"})

    return success(_current_profile(), "Profil diperbarui")


# ------------------------------------------------------------- DEVICE
@mobile_bp.post("/devices")
@firebase_user_required
def register_device():
    if g.account is None:
        return _not_registered()

    body = request.get_json(silent=True) or {}
    token = str(body.get("fcm_token", "")).strip()
    if not token:
        return failure("fcm_token wajib diisi", 422, {"fcm_token": "wajib diisi"})

    already_registered = fetch_one(
        "SELECT id FROM devices WHERE fcm_token = %s", (token,)
    )
    # Token yang sama BISA berpindah pemilik (HP sama, ganti akun),
    # karena itu user_id ikut diperbarui saat terjadi duplikat.
    mutate(
        "INSERT INTO devices (user_id, fcm_token, platform, device_name) "
        "VALUES (%s, %s, %s, %s) "
        "ON DUPLICATE KEY UPDATE user_id = VALUES(user_id), "
        "platform = VALUES(platform), device_name = VALUES(device_name), "
        "last_seen_at = NOW()",
        (
            g.account["id"],
            token,
            body.get("platform", "android"),
            body.get("device_name"),
        ),
    )
    device = fetch_one("SELECT * FROM devices WHERE fcm_token = %s", (token,))

    if already_registered:
        return success(device, "Device diperbarui")
    return success(device, "Device terdaftar", 201)


@mobile_bp.delete("/devices/<path:fcm_token>")
@firebase_user_required
def unregister_device(fcm_token: str):
    if g.account is None:
        return _not_registered()

    deleted = mutate(
        "DELETE FROM devices WHERE fcm_token = %s AND user_id = %s",
        (fcm_token, g.account["id"]),
    )
    if not deleted:
        return failure("Device tidak ditemukan", 404)
    return success(None, "Device dihapus")


# ---------------------------------------------------------- NOTIFIKASI
@mobile_bp.get("/notifications")
@firebase_user_required
def my_notifications():
    """Query opsional: ?unread=1, ?limit=20, ?offset=0."""
    if g.account is None:
        return _not_registered()

    limit = min(request.args.get("limit", 20, type=int), 100)
    offset = max(request.args.get("offset", 0, type=int), 0)
    only_unread = request.args.get("unread") in ("1", "true")

    condition = "r.user_id = %s" + (" AND r.is_read = 0" if only_unread else "")
    rows = fetch_all(
        "SELECT n.id, n.title, n.body, n.image_url, n.data, n.target_type, "
        "n.created_at, r.is_read, r.read_at "
        "FROM notification_recipients r "
        "JOIN notifications n ON n.id = r.notification_id "
        f"WHERE {condition} ORDER BY n.created_at DESC, n.id DESC "
        "LIMIT %s OFFSET %s",
        (g.account["id"], limit, offset),
    )
    unread = fetch_one(
        "SELECT COUNT(*) AS total FROM notification_recipients "
        "WHERE user_id = %s AND is_read = 0",
        (g.account["id"],),
    )["total"]

    return success(
        [serialize_notification(row) for row in rows],
        unread_count=unread,
    )


@mobile_bp.patch("/notifications/<int:notification_id>/read")
@firebase_user_required
def mark_read(notification_id: int):
    if g.account is None:
        return _not_registered()

    row = fetch_one(
        "SELECT is_read FROM notification_recipients "
        "WHERE notification_id = %s AND user_id = %s",
        (notification_id, g.account["id"]),
    )
    if row is None:
        return failure("Notifikasi tidak ditemukan", 404)

    if not row["is_read"]:
        mutate(
            "UPDATE notification_recipients SET is_read = 1, read_at = NOW() "
            "WHERE notification_id = %s AND user_id = %s",
            (notification_id, g.account["id"]),
        )
    return success(
        {"id": notification_id, "is_read": True},
        "Ditandai sudah dibaca",
    )


@mobile_bp.patch("/notifications/read-all")
@firebase_user_required
def mark_all_read():
    if g.account is None:
        return _not_registered()

    changed = mutate(
        "UPDATE notification_recipients SET is_read = 1, read_at = NOW() "
        "WHERE user_id = %s AND is_read = 0",
        (g.account["id"],),
    )
    return success(
        {"updated": changed},
        f"{changed} notifikasi ditandai dibaca",
    )
