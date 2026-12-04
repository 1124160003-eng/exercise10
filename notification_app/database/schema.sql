-- =====================================================================
--  Database: kampus_notif
--  Dipakai oleh Notification App (Flask + MySQL)
--
--  Import lewat HeidiSQL / phpMyAdmin, atau dari terminal:
--      mysql -u root < database/schema.sql
--      mysql -u root < database/seed.sql   (opsional)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS kampus_notif
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE kampus_notif;

-- ---------------------------------------------------------------------
-- 1. users
--    Akun login berada di Firebase Authentication. Tabel ini menyimpan
--    profil tambahan (NIM, prodi, angkatan, dst.) dengan firebase_uid
--    sebagai penghubung.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    firebase_uid   VARCHAR(128) NOT NULL UNIQUE,
    email          VARCHAR(255) NOT NULL,
    name           VARCHAR(100) NULL,
    nim            VARCHAR(20)  NULL UNIQUE,
    prodi          VARCHAR(100) NULL,
    angkatan       SMALLINT     NULL,
    phone          VARCHAR(20)  NULL,
    photo_url      VARCHAR(500) NULL,
    role           ENUM('mahasiswa', 'dosen', 'admin') NOT NULL DEFAULT 'mahasiswa',
    is_active      TINYINT(1)   NOT NULL DEFAULT 1,
    last_login_at  DATETIME     NULL,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                ON UPDATE CURRENT_TIMESTAMP
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 2. devices
--    Satu user boleh punya lebih dari satu HP. Setiap HP menyimpan
--    satu FCM registration token yang unik.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS devices (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT          NOT NULL,
    fcm_token     VARCHAR(512) NOT NULL UNIQUE,
    platform      VARCHAR(20)  NOT NULL DEFAULT 'android',
    device_name   VARCHAR(100) NULL,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_devices_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 3. notifications
--    Satu baris untuk setiap notifikasi yang dikirim dari web admin.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    target_type   ENUM('user', 'all', 'topic', 'prodi') NOT NULL,
    target        VARCHAR(255) NULL,
    title         VARCHAR(255) NOT NULL,
    body          TEXT         NOT NULL,
    image_url     VARCHAR(500) NULL,
    data          JSON         NULL,
    sent_count    INT          NOT NULL DEFAULT 0,
    failed_count  INT          NOT NULL DEFAULT 0,
    fcm_response  TEXT         NULL,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 4. notification_recipients
--    Kotak masuk setiap user + status sudah dibaca atau belum.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notification_recipients (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    notification_id  INT        NOT NULL,
    user_id          INT        NOT NULL,
    is_read          TINYINT(1) NOT NULL DEFAULT 0,
    read_at          DATETIME   NULL,
    UNIQUE KEY uq_recipient (notification_id, user_id),
    CONSTRAINT fk_recipients_notification FOREIGN KEY (notification_id)
        REFERENCES notifications (id) ON DELETE CASCADE,
    CONSTRAINT fk_recipients_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;
