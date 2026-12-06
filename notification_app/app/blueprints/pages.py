"""Halaman WEB ADMIN.

Route di sini hanya mengembalikan HTML. Data tetap diambil oleh
JavaScript melalui API /api/... (header X-API-Key), sama seperti
aplikasi Flutter mengambil data melalui API.
"""
from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def send_page():
    return render_template("send.html", page="send")


@pages_bp.get("/users")
def users_page():
    return render_template("users.html", page="users")


@pages_bp.get("/devices")
def devices_page():
    return render_template("devices.html", page="devices")


@pages_bp.get("/history")
def history_page():
    return render_template("history.html", page="history")
