"""Titik masuk aplikasi Notification App.

Cara menjalankan:
    python run.py
"""
import os
import socket

from app import create_app
from app.config import Settings

app = create_app()


def _detect_lan_ip() -> str:
    """Cari alamat IP laptop di jaringan lokal (untuk diakses dari HP)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def _print_startup_banner() -> None:
    inside_docker = os.path.exists("/.dockerenv")
    lan_ip = "IP-LAPTOP (cek ipconfig)" if inside_docker else _detect_lan_ip()
    lines = [
        "=" * 64,
        " Notification App - API & Web Admin" + (" [Docker]" if inside_docker else ""),
        f"  Web admin      : http://localhost:{Settings.PORT}",
        f"  Dari emulator  : http://10.0.2.2:{Settings.PORT}/api",
        f"  Dari HP (WiFi) : http://{lan_ip}:{Settings.PORT}/api",
        "=" * 64,
    ]
    print("\n".join(lines))


if __name__ == "__main__":
    _print_startup_banner()
    app.run(host=Settings.HOST, port=Settings.PORT, debug=True)
