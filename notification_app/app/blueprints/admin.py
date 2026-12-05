"""Endpoint JSON untuk WEB ADMIN (bisa juga diuji dari Postman).

Seluruh endpoint pada blueprint ini memerlukan header:
    X-API-Key: <ADMIN_API_KEY dari .env>

| Method | Endpoint                        | Fungsi                              |
|--------|---------------------------------|-------------------------------------|
| GET    | /api/stats                      | ringkasan jumlah data               |
| GET    | /api/users                      | daftar user + filter                |
| GET    | /api/users/<id>                 | detail user, device, statistik      |
| GET    | /api/users/<id>/notifications   | notifikasi yang diterima user       |
| PUT    | /api/users/<id>                 | ubah profil / role / status aktif   |
| DELETE | /api/users/<id>                 | hapus user                          |
| GET    | /api/prodi                      | daftar prodi (untuk dropdown)       |
| GET    | /api/devices                    | daftar device + pemilik             |
| DELETE | /api/devices/<id>               | hapus device                        |
| GET    | /api/notifications              | riwayat notifikasi                  |
| GET    | /api/notifications/<id>         | detail + status baca penerima       |
| POST   | /api/notifications              | kirim notifikasi baru               |
"""
from flask import Blueprint, request
from pymysql.err import IntegrityError

from ..db import fetch_one, mutate
from ..responses import failure, success
from ..security import admin_required
from ..services import accounts, messaging
from ..validators import sanitize_profile, update_statement

admin_bp = Blueprint("admin", __name__, url_prefix="/api")


@admin_bp.before_request
@admin_required
def verify_api_key():
    """Dijalankan sebelum setiap endpoint pada blueprint ini."""
    return None


# ----------------------------------------------------------- STATISTIK
@admin_bp.get("/stats")
def stats():
    summary = fetch_one(
        "SELECT "
        " (SELECT COUNT(*) FROM users) AS users, "
        " (SELECT COUNT(*) FROM devices) AS devices, "
        " (SELECT COUNT(*) FROM notifications) AS notifications, "
        " (SELECT COUNT(*) FROM notification_recipients WHERE is_read = 0) AS unread"
    )
    return success(summary)


# ---------------------------------------------------------------- USER
@admin_bp.get("/users")
def users():
    """Filter opsional: ?search=budi&prodi=Teknik%20Informatika&role=mahasiswa&angkatan=2023"""
    rows = accounts.list_users(
        search=request.args.get("search", "").strip(),
        prodi=request.args.get("prodi", "").strip(),
        role=request.args.get("role", "").strip(),
        angkatan=request.args.get("angkatan", "").strip(),
    )
    return success(rows, total=len(rows))


@admin_bp.get("/users/<int:user_id>")
def user_detail(user_id: int):
    user = accounts.get_user_detail(user_id)
    if user is None:
        return failure("User tidak ditemukan", 404)
    return success(user)


@admin_bp.get("/users/<int:user_id>/notifications")
def user_notifications(user_id: int):
    if not accounts.account_exists(user_id):
        return failure("User tidak ditemukan", 404)
    rows = accounts.user_notifications(user_id)
    return success(rows, total=len(rows))


@admin_bp.put("/users/<int:user_id>")
def update_user(user_id: int):
    if not accounts.account_exists(user_id):
        return failure("User tidak ditemukan", 404)

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return failure("Body harus JSON object", 400)

    values, errors = sanitize_profile(body, allow_admin_fields=True)
    if errors:
        return failure("Data tidak valid", 422, errors)
    if not values:
        return failure("Tidak ada field yang diubah", 400)

    try:
        mutate(
            update_statement("users", values, "id = %s"),
            (*values.values(), user_id),
        )
    except IntegrityError:
        return failure("NIM sudah dipakai user lain", 409, {"nim": "NIM sudah terdaftar"})

    return success(accounts.get_user_detail(user_id), "Profil user diperbarui")


@admin_bp.delete("/users/<int:user_id>")
def delete_user(user_id: int):
    if not accounts.delete_user(user_id):
        return failure("User tidak ditemukan", 404)
    return success(None, "User dihapus (beserta device & kotak masuknya)")


@admin_bp.get("/prodi")
def prodi_list():
    return success(accounts.prodi_summary())


# -------------------------------------------------------------- DEVICE
@admin_bp.get("/devices")
def devices():
    rows = accounts.list_devices()
    return success(rows, total=len(rows))


@admin_bp.delete("/devices/<int:device_id>")
def delete_device(device_id: int):
    if not accounts.delete_device(device_id):
        return failure("Device tidak ditemukan", 404)
    return success(None, "Device dihapus")


# --------------------------------------------------------- NOTIFIKASI
@admin_bp.get("/notifications")
def notification_history():
    limit = request.args.get("limit", 50, type=int)
    return success(messaging.list_notifications(limit))


@admin_bp.get("/notifications/<int:notification_id>")
def notification_detail(notification_id: int):
    notification = messaging.get_notification(notification_id)
    if notification is None:
        return failure("Notifikasi tidak ditemukan", 404)
    return success(notification)


@admin_bp.post("/notifications")
def create_notification():
    """Body JSON:

    {
      "target_type": "user" | "all" | "topic" | "prodi",
      "user_id": 1,                 ← wajib untuk target "user"
      "topic": "kelas",             ← wajib untuk target "topic"
      "prodi": "Sistem Informasi",  ← wajib untuk target "prodi"
      "title": "Judul",
      "body": "Isi pesan",
      "image": "https://...",       ← opsional
      "data": {"kategori": "pengumuman"}  ← opsional
    }
    """
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return failure("Body harus JSON object", 400)

    try:
        result = messaging.send_notification(body)
    except messaging.DeliveryError as exc:
        return failure(exc.message, exc.status, exc.errors)

    message = (
        "Notifikasi disimpan & dikirim"
        if result["failed_count"] == 0
        else "Notifikasi disimpan, sebagian gagal dikirim"
    )
    return success(result, message, 201)
