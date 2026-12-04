-- =====================================================================
--  Data contoh (OPSIONAL)
--  Berguna agar web admin tidak kosong sebelum ada mahasiswa yang
--  login dari aplikasi. User seed tidak punya akun Firebase/device,
--  jadi notifikasi untuk mereka hanya tersimpan di database.
-- =====================================================================
USE kampus_notif;

INSERT IGNORE INTO users
    (firebase_uid, email, name, nim, prodi, angkatan, phone, role)
VALUES
    ('seed-user-01', 'raka@kampus.ac.id', 'Raka Pratama', '2311001', 'Teknik Informatika', 2023, '081300000011', 'mahasiswa'),
    ('seed-user-02', 'nabila@kampus.ac.id', 'Nabila Putri', '2311002', 'Teknik Informatika', 2023, '081300000012', 'mahasiswa'),
    ('seed-user-03', 'fajar@kampus.ac.id', 'Fajar Nugroho', '2222011', 'Sistem Informasi', 2022, '081300000013', 'mahasiswa'),
    ('seed-user-04', 'intan@kampus.ac.id', 'Intan Maharani', '2222012', 'Sistem Informasi', 2022, NULL, 'mahasiswa'),
    ('seed-user-05', 'bambang@kampus.ac.id', 'Dr. Bambang', NULL, 'Teknik Informatika', NULL, '081300000099', 'dosen');
