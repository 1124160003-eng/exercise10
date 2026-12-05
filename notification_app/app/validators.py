"""Validasi input profil dan pembentuk query UPDATE."""
import re

PHONE_PATTERN = re.compile(r"^[0-9+\-\s]{8,20}$")
NIM_PATTERN = re.compile(r"^[0-9A-Za-z]{5,20}$")
VALID_ROLES = ("mahasiswa", "dosen", "admin")

PROFILE_FIELDS = ("name", "nim", "prodi", "angkatan", "phone")
ADMIN_FIELDS = ("role", "is_active")


def sanitize_profile(body: dict, allow_admin_fields: bool = False) -> tuple[dict, dict]:
    """Ambil hanya field profil yang dikirim (partial update).

    Mengembalikan pasangan (data_bersih, errors).
    """
    allowed = PROFILE_FIELDS + (ADMIN_FIELDS if allow_admin_fields else ())

    data: dict = {}
    errors: dict = {}

    for field in allowed:
        if field not in body:
            continue
        value = body[field]
        if isinstance(value, str):
            value = value.strip() or None
        data[field] = value

    if "name" in data and data["name"] is not None and len(data["name"]) > 100:
        errors["name"] = "Nama maksimal 100 karakter"

    if data.get("nim") is not None and not NIM_PATTERN.match(str(data["nim"])):
        errors["nim"] = "NIM 5-20 karakter, hanya huruf/angka"

    if data.get("phone") is not None and not PHONE_PATTERN.match(str(data["phone"])):
        errors["phone"] = "Nomor HP tidak valid"

    if data.get("angkatan") is not None:
        try:
            data["angkatan"] = int(data["angkatan"])
            if not 1990 <= data["angkatan"] <= 2100:
                raise ValueError
        except (TypeError, ValueError):
            errors["angkatan"] = "Angkatan harus berupa tahun, contoh 2024"

    if "role" in data and data["role"] not in VALID_ROLES:
        errors["role"] = f"Role harus salah satu dari {', '.join(VALID_ROLES)}"

    if "is_active" in data:
        data["is_active"] = 1 if data["is_active"] else 0

    return data, errors


def update_statement(table: str, values: dict, condition: str) -> str:
    """Susun 'UPDATE table SET a=%s, b=%s WHERE ...' dari dict.

    Nama kolom berasal dari daftar field yang diizinkan, bukan dari
    input mentah user, sehingga aman dari SQL injection.
    """
    assignments = ", ".join(f"{column} = %s" for column in values)
    return f"UPDATE {table} SET {assignments} WHERE {condition}"
