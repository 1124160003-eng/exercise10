"""Mengubah baris database menjadi bentuk yang siap dikirim sebagai JSON."""
import json


def serialize_user(row: dict | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    result["is_active"] = bool(result.get("is_active"))
    return result


def serialize_notification(row: dict) -> dict:
    result = dict(row)
    raw_data = result.get("data")
    result["data"] = json.loads(raw_data) if raw_data else {}
    if "is_read" in result:
        result["is_read"] = bool(result["is_read"])
    return result
