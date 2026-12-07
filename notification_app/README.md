# Notification App — API + Web Admin (Flask + MySQL)

Backend notifikasi kampus untuk **Materi 8 (API Fundamental)** dan
**Materi 9 (Flutter + API)**. Satu aplikasi Flask melayani dua client:
web admin di browser dan aplikasi Flutter di HP.

## Identitas Mahasiswa

- **Nama:** Given Ezra Dominic Keo
- **NIM:** 1124160003
- **Kelas:** TI24SE2
- **Program Studi:** Teknik Informatika
- **Perguruan Tinggi:** Global Institute

## Gambaran Singkat

```
 Web Admin (browser) ──fetch + X-API-Key─────────┐
                                                 ▼
                                        Flask /api/...  ──► MySQL (kampus_notif)
                                                 ▲       └─► FCM ──► HP
 Aplikasi Flutter ──http + Bearer Firebase token─┘
```

- Akun login dikelola **Firebase Authentication**.
- Profil tambahan (NIM, prodi, angkatan, dst.) disimpan di **MySQL**.
- Setiap HP mendaftarkan **FCM token** agar bisa menerima push notification.
- Web admin memakai header **X-API-Key**, aplikasi Flutter memakai
  **Firebase ID Token**.

## Struktur Folder

```
notification_app/
├── run.py                     ← titik masuk aplikasi
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── postman_collection.json
├── database/
│   ├── schema.sql             ← struktur database
│   └── seed.sql               ← data contoh (opsional)
└── app/
    ├── __init__.py            ← application factory, JSON provider, error handler
    ├── config.py              ← membaca .env
    ├── db.py                  ← koneksi MySQL (PyMySQL)
    ├── security.py            ← admin_required & firebase_user_required
    ├── push.py                ← pengiriman FCM HTTP v1
    ├── validators.py          ← validasi profil
    ├── serializers.py         ← konversi baris database → JSON
    ├── blueprints/
    │   ├── admin.py           ← /api/...        (web admin)
    │   ├── mobile.py          ← /api/me/...     (aplikasi Flutter)
    │   └── pages.py           ← halaman HTML web admin
    ├── services/
    │   ├── accounts.py        ← query user & device
    │   └── messaging.py       ← kirim notifikasi & riwayat
    ├── templates/             ← send, users, devices, history
    └── static/                ← api.js & style.css
```

## Menjalankan Tanpa Docker

1. **MySQL** — buka Laragon, klik *Start All*. Import database:
   ```bash
   mysql -u root < database/schema.sql
   mysql -u root < database/seed.sql      # opsional
   ```
2. **Konfigurasi** — salin `.env.example` menjadi `.env`, lalu isi
   `ADMIN_API_KEY` dengan teks acak.
3. **Service account Firebase** — letakkan `service-account.json` di folder
   `notification_app/`, atau di `../notification_sender/`, atau isi
   `SERVICE_ACCOUNT_FILE` pada `.env`.
4. **Install & jalankan**:
   ```bash
   cd notification_app
   python -m venv venv
   venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
   pip install -r requirements.txt
   python run.py
   ```
5. Buka <http://localhost:5000>, isi **API Key** di panel kiri, lalu klik
   **Simpan**.

Saat start, terminal menampilkan alamat untuk emulator (`10.0.2.2`) dan
untuk HP fisik (IP laptop di WiFi yang sama).

## Menjalankan Dengan Docker Compose

Cukup Docker Desktop:

```bash
cd notification_app
copy .env.example .env             # Linux/macOS: cp .env.example .env
# isi ADMIN_API_KEY di .env
docker compose up --build
```

| Service | Keterangan |
|---|---|
| `db` | MySQL 8.4. `schema.sql` + `seed.sql` diimpor otomatis saat pertama dibuat. Dari laptop: `127.0.0.1:3307`, user `root`, password `MYSQL_ROOT_PASSWORD` (default `rahasia`). |
| `api` | Flask `run.py` (API + web admin) di <http://localhost:5000>. Kode di-mount sehingga perubahan langsung terpakai. |

Perintah berguna:

| Perintah | Fungsi |
|---|---|
| `docker compose up -d --build` | Jalankan di background |
| `docker compose logs -f api` | Lihat log Flask |
| `docker compose down` | Hentikan (data MySQL tetap ada) |
| `docker compose down -v` | Hentikan + hapus data |
| `docker compose exec db mysql -uroot -prahasia kampus_notif` | Masuk console MySQL |

## Endpoint

| Untuk | Header | Endpoint |
|---|---|---|
| Umum | – | `GET /api/health` |
| Web admin | `X-API-Key` | `GET /api/stats`, `GET/PUT/DELETE /api/users[/<id>]`, `GET /api/users/<id>/notifications`, `GET /api/prodi`, `GET/DELETE /api/devices[/<id>]`, `GET/POST /api/notifications`, `GET /api/notifications/<id>` |
| Aplikasi | `Authorization: Bearer <Firebase ID token>` | `POST /api/me/login`, `GET/PUT /api/me`, `POST/DELETE /api/me/devices[/<fcm_token>]`, `GET /api/me/notifications`, `PATCH /api/me/notifications/<id>/read`, `PATCH /api/me/notifications/read-all` |

Semua respons memakai format seragam:

```json
{ "success": true,  "message": "...", "data": ... }
{ "success": false, "message": "...", "errors": { "field": "..." } }
```

Contoh request lengkap tersedia di `postman_collection.json`. Ganti variabel
`apiKey` dan `firebaseToken` sesuai milik Anda.

## Target Notifikasi

`POST /api/notifications` menerima `target_type`:

| target_type | Field tambahan | Penerima |
|---|---|---|
| `user` | `user_id` | Satu user |
| `prodi` | `prodi` | Semua user aktif pada prodi tersebut |
| `all` | – | Semua user aktif |
| `topic` | `topic` | Semua device yang subscribe topic tersebut |

Jika FCM token sudah tidak berlaku (`UNREGISTERED` / 404), device otomatis
dihapus dari database.

## Catatan Keamanan

- `.env` dan `service-account.json` tidak boleh di-commit (sudah ada di
  `.gitignore` dan `.dockerignore`).
- `ADMIN_API_KEY` jangan dibagikan.
- Firebase ID Token diverifikasi tanda tangan, audience project, dan masa
  berlakunya sebelum request aplikasi diproses.
