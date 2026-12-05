"""Riwayat notifikasi dan proses pengiriman lewat FCM."""
import json

from .. import push
from ..db import fetch_all, fetch_one, mutate, mutate_many
from ..serializers import serialize_notification

TARGET_TYPES = ("user", "all", "topic", "prodi")


class DeliveryError(Exception):
    """Kesalahan yang aman ditampilkan langsung ke client."""

    def __init__(self, message: str, status: int = 400, errors: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.errors = errors


def list_notifications(limit: int = 50) -> list[dict]:
    limit = max(1, min(limit, 200))
    rows = fetch_all(
        "SELECT n.*, COUNT(r.id) AS recipient_count, "
        "COALESCE(SUM(r.is_read), 0) AS read_count "
        "FROM notifications n "
        "LEFT JOIN notification_recipients r ON r.notification_id = n.id "
        "GROUP BY n.id ORDER BY n.created_at DESC, n.id DESC LIMIT %s",
        (limit,),
    )
    for row in rows:
        row.pop("fcm_response", None)  # terlalu panjang untuk halaman daftar
    return [serialize_notification(row) for row in rows]


def get_notification(notification_id: int) -> dict | None:
    row = fetch_one("SELECT * FROM notifications WHERE id = %s", (notification_id,))
    if row is None:
        return None

    notification = serialize_notification(row)
    notification["fcm_response"] = (
        json.loads(row["fcm_response"]) if row["fcm_response"] else None
    )
    recipients = fetch_all(
        "SELECT u.id AS user_id, u.name, u.email, u.nim, r.is_read, r.read_at "
        "FROM notification_recipients r JOIN users u ON u.id = r.user_id "
        "WHERE r.notification_id = %s ORDER BY r.is_read DESC, u.name",
        (notification_id,),
    )
    for recipient in recipients:
        recipient["is_read"] = bool(recipient["is_read"])
    notification["recipients"] = recipients
    return notification


def _parse_payload(body: dict) -> dict:
    target_type = body.get("target_type")
    title = str(body.get("title", "")).strip()
    text = str(body.get("body", "")).strip()
    image = str(body.get("image") or "").strip() or None
    extra_data = body.get("data") or {}

    errors: dict = {}
    if target_type not in TARGET_TYPES:
        errors["target_type"] = "Harus 'user', 'all', 'topic', atau 'prodi'"
    if not title:
        errors["title"] = "Judul wajib diisi"
    if not text:
        errors["body"] = "Isi pesan wajib diisi"
    if not isinstance(extra_data, dict):
        errors["data"] = "data harus JSON object"
    if target_type == "topic" and not str(body.get("topic", "")).strip():
        errors["topic"] = "Nama topic wajib diisi"
    if target_type == "prodi" and not str(body.get("prodi", "")).strip():
        errors["prodi"] = "Nama prodi wajib diisi"
    if target_type == "user" and not isinstance(body.get("user_id"), int):
        errors["user_id"] = "user_id (angka) wajib diisi"

    if errors:
        raise DeliveryError("Data tidak valid", 422, errors)

    return {
        "target_type": target_type,
        "title": title,
        "body": text,
        "image": image,
        "data": extra_data,
        "topic": str(body.get("topic", "")).strip(),
        "prodi": str(body.get("prodi", "")).strip(),
        "user_id": body.get("user_id"),
    }


def _resolve_recipients(request_data: dict) -> tuple[list[int], str | None]:
    target_type = request_data["target_type"]

    if target_type == "user":
        user = fetch_one(
            "SELECT id, email FROM users WHERE id = %s",
            (request_data["user_id"],),
        )
        if user is None:
            raise DeliveryError("User tujuan tidak ditemukan", 404)
        return [user["id"]], user["email"]

    if target_type == "prodi":
        prodi = request_data["prodi"]
        rows = fetch_all(
            "SELECT id FROM users WHERE prodi = %s AND is_active = 1",
            (prodi,),
        )
        return [row["id"] for row in rows], prodi

    # "all" dan "topic": aplikasi otomatis subscribe topic "kelas",
    # sehingga semua user aktif dianggap penerima.
    rows = fetch_all("SELECT id FROM users WHERE is_active = 1")
    target = request_data["topic"] if target_type == "topic" else None
    return [row["id"] for row in rows], target


def send_notification(body: dict) -> dict:
    """Simpan notifikasi + penerima, kirim ke FCM, lalu catat hasilnya."""
    request_data = _parse_payload(body)
    recipients, target = _resolve_recipients(request_data)

    notification_id = mutate(
        "INSERT INTO notifications "
        "(target_type, target, title, body, image_url, data) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (
            request_data["target_type"],
            target,
            request_data["title"],
            request_data["body"],
            request_data["image"],
            json.dumps(request_data["data"], ensure_ascii=False),
        ),
    )

    mutate_many(
        "INSERT INTO notification_recipients (notification_id, user_id) "
        "VALUES (%s, %s)",
        [(notification_id, user_id) for user_id in recipients],
    )

    payload_data = {**request_data["data"], "notification_id": notification_id}
    results: list[dict] = []
    sent = 0
    failed = 0

    try:
        if request_data["target_type"] == "topic":
            message = push.compose(
                "topic",
                target,
                request_data["title"],
                request_data["body"],
                request_data["image"],
                payload_data,
            )
            status, response = push.deliver(message)
            results.append({"topic": target, "status": status, "response": response})
            sent, failed = (1, 0) if status == 200 else (0, 1)
        elif recipients:
            placeholders = ", ".join(["%s"] * len(recipients))
            devices = fetch_all(
                "SELECT d.id, d.fcm_token, u.email FROM devices d "
                "JOIN users u ON u.id = d.user_id "
                f"WHERE d.user_id IN ({placeholders})",
                tuple(recipients),
            )
            for device in devices:
                message = push.compose(
                    "token",
                    device["fcm_token"],
                    request_data["title"],
                    request_data["body"],
                    request_data["image"],
                    payload_data,
                )
                status, response = push.deliver(message)
                item = {
                    "device_id": device["id"],
                    "email": device["email"],
                    "status": status,
                }
                if status == 200:
                    sent += 1
                else:
                    failed += 1
                    item["response"] = response
                    if push.token_is_invalid(status, response):
                        mutate("DELETE FROM devices WHERE id = %s", (device["id"],))
                        item["note"] = "Token tidak berlaku → device dihapus otomatis"
                results.append(item)
    except Exception as exc:  # service account hilang, internet mati, dll.
        results.append({"error": str(exc)})
        failed += 1

    mutate(
        "UPDATE notifications SET sent_count = %s, failed_count = %s, "
        "fcm_response = %s WHERE id = %s",
        (sent, failed, json.dumps(results, ensure_ascii=False), notification_id),
    )

    return {
        "id": notification_id,
        "recipient_count": len(recipients),
        "sent_count": sent,
        "failed_count": failed,
        "results": results,
    }
