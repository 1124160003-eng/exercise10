"""Pembentuk respons JSON agar format semua endpoint konsisten.

Berhasil : {"success": true,  "message": "...", "data": ...}
Gagal    : {"success": false, "message": "...", "errors": {...}}
"""
from flask import jsonify


def success(data=None, message: str = "OK", status: int = 200, **meta):
    payload = {"success": True, "message": message, "data": data}
    payload.update(meta)
    return jsonify(payload), status


def failure(message: str, status: int = 400, errors: dict | None = None):
    payload = {"success": False, "message": message}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status
