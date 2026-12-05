"""Query data user dan device untuk web admin."""
from ..db import fetch_all, fetch_one, mutate
from ..serializers import serialize_notification, serialize_user

USER_COLUMNS = (
    "id",
    "firebase_uid",
    "email",
    "name",
    "nim",
    "prodi",
    "angkatan",
    "phone",
    "photo_url",
    "role",
    "is_active",
    "last_login_at",
    "created_at",
    "updated_at",
)

_USER_SELECT = ", ".join(USER_COLUMNS)


def list_users(search: str = "", prodi: str = "", role: str = "", angkatan: str = "") -> list[dict]:
    conditions = ["1=1"]
    params: list = []

    if search:
        conditions.append("(u.name LIKE %s OR u.email LIKE %s OR u.nim LIKE %s)")
        keyword = f"%{search}%"
        params.extend([keyword, keyword, keyword])

    for column, value in (("prodi", prodi), ("role", role), ("angkatan", angkatan)):
        if value:
            conditions.append(f"u.{column} = %s")
            params.append(value)

    columns = ", ".join(f"u.{column}" for column in USER_COLUMNS)
    rows = fetch_all(
        f"SELECT {columns}, COUNT(d.id) AS device_count "
        "FROM users u LEFT JOIN devices d ON d.user_id = u.id "
        f"WHERE {' AND '.join(conditions)} "
        "GROUP BY u.id ORDER BY u.name IS NULL, u.name, u.email",
        params,
    )
    return [serialize_user(row) for row in rows]


def get_user(user_id: int) -> dict | None:
    return serialize_user(
        fetch_one(f"SELECT {_USER_SELECT} FROM users WHERE id = %s", (user_id,))
    )


def get_user_detail(user_id: int) -> dict | None:
    user = get_user(user_id)
    if user is None:
        return None

    user["devices"] = fetch_all(
        "SELECT id, platform, device_name, created_at, last_seen_at, "
        "CONCAT(LEFT(fcm_token, 20), '...') AS fcm_token_short "
        "FROM devices WHERE user_id = %s ORDER BY last_seen_at DESC",
        (user_id,),
    )
    user["notification_stats"] = fetch_one(
        "SELECT COUNT(*) AS received, COALESCE(SUM(is_read), 0) AS read_count "
        "FROM notification_recipients WHERE user_id = %s",
        (user_id,),
    )
    return user


def user_notifications(user_id: int) -> list[dict]:
    rows = fetch_all(
        "SELECT n.id, n.title, n.body, n.image_url, n.data, n.target_type, "
        "n.target, n.created_at, r.is_read, r.read_at "
        "FROM notification_recipients r "
        "JOIN notifications n ON n.id = r.notification_id "
        "WHERE r.user_id = %s ORDER BY n.created_at DESC, n.id DESC",
        (user_id,),
    )
    return [serialize_notification(row) for row in rows]


def prodi_summary() -> list[dict]:
    return fetch_all(
        "SELECT prodi, COUNT(*) AS total FROM users "
        "WHERE prodi IS NOT NULL GROUP BY prodi ORDER BY prodi"
    )


def list_devices() -> list[dict]:
    return fetch_all(
        "SELECT d.id, d.platform, d.device_name, d.created_at, d.last_seen_at, "
        "CONCAT(LEFT(d.fcm_token, 20), '...') AS fcm_token_short, "
        "u.id AS user_id, u.name AS user_name, u.email AS user_email "
        "FROM devices d JOIN users u ON u.id = d.user_id "
        "ORDER BY d.last_seen_at DESC"
    )


def delete_device(device_id: int) -> int:
    return mutate("DELETE FROM devices WHERE id = %s", (device_id,))


def delete_user(user_id: int) -> int:
    return mutate("DELETE FROM users WHERE id = %s", (user_id,))


def account_exists(user_id: int) -> bool:
    return fetch_one("SELECT id FROM users WHERE id = %s", (user_id,)) is not None
