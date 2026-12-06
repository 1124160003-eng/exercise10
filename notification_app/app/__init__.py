"""Application factory untuk Notification App."""
from datetime import date, datetime
from decimal import Decimal

from flask import Flask, request
from flask.json.provider import DefaultJSONProvider
from pymysql.err import OperationalError
from werkzeug.exceptions import HTTPException

from .config import Settings
from .db import close_connection
from .responses import failure, success

HTTP_ERROR_MESSAGES = {
    400: "Request tidak valid",
    404: "Endpoint tidak ditemukan. Periksa kembali URL-nya.",
    405: "Method HTTP tidak diizinkan untuk endpoint ini",
}


class APIJSONProvider(DefaultJSONProvider):
    """Membuat datetime dan Decimal aman dikirim sebagai JSON."""

    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return int(obj) if obj == obj.to_integral_value() else float(obj)
        return super().default(obj)


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["DB_OPTIONS"] = Settings.db_options()
    app.config["ADMIN_API_KEY"] = Settings.ADMIN_API_KEY
    app.config["SERVICE_ACCOUNT_FILE"] = str(Settings.SERVICE_ACCOUNT_FILE)

    app.json = APIJSONProvider(app)
    app.json.ensure_ascii = False
    app.teardown_appcontext(close_connection)

    from .blueprints.admin import admin_bp
    from .blueprints.mobile import mobile_bp
    from .blueprints.pages import pages_bp

    app.register_blueprint(admin_bp)
    app.register_blueprint(mobile_bp)
    app.register_blueprint(pages_bp)

    @app.get("/api/health")
    def health():
        """Cek cepat apakah server hidup. Tidak memerlukan autentikasi."""
        return success(
            {"status": "up", "server_time": datetime.now()},
            "Server berjalan",
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        if request.path.startswith("/api/"):
            message = HTTP_ERROR_MESSAGES.get(exc.code, exc.name)
            return failure(message, exc.code)
        return exc

    @app.errorhandler(OperationalError)
    def handle_database_error(exc: OperationalError):
        return failure(f"Gagal terhubung ke database MySQL: {exc.args[-1]}", 503)

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        app.logger.exception(exc)
        if request.path.startswith("/api/"):
            return failure(f"Terjadi kesalahan di server: {exc}", 500)
        return "Terjadi kesalahan di server. Periksa log di terminal.", 500

    return app
