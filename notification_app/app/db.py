"""Akses MySQL memakai PyMySQL tanpa ORM.

Satu koneksi dibuat untuk setiap request Flask (disimpan di flask.g),
kemudian ditutup otomatis lewat teardown_appcontext.
"""
import pymysql
from flask import current_app, g


def get_connection():
    if "_conn" not in g:
        g._conn = pymysql.connect(
            **current_app.config["DB_OPTIONS"],
            cursorclass=pymysql.cursors.DictCursor,
        )
    return g._conn


def close_connection(_exc=None) -> None:
    conn = g.pop("_conn", None)
    if conn is not None:
        conn.close()


def fetch_all(sql: str, params=()) -> list[dict]:
    """Ambil semua baris hasil SELECT."""
    with get_connection().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def fetch_one(sql: str, params=()) -> dict | None:
    """Ambil satu baris hasil SELECT (None jika kosong)."""
    with get_connection().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()


def mutate(sql: str, params=()) -> int:
    """Jalankan INSERT/UPDATE/DELETE.

    Mengembalikan id baris baru untuk INSERT, atau jumlah baris
    yang terpengaruh untuk UPDATE/DELETE.
    """
    with get_connection().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.lastrowid or cursor.rowcount


def mutate_many(sql: str, rows: list[tuple]) -> int:
    """Jalankan INSERT yang sama untuk banyak baris sekaligus."""
    if not rows:
        return 0
    with get_connection().cursor() as cursor:
        cursor.executemany(sql, rows)
        return cursor.rowcount
