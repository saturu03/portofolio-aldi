# Analisis Video Referensi — Hungry Shark

**Tanggal:** 29 November 2026  
**Tujuan:** Mendokumentasikan referensi video yang diminta sebagai dasar fitur game, sekaligus memisahkan fakta yang benar-benar dapat diakses dari asumsi desain.

## 1. Sumber video

| # | ID video | Judul yang dapat diambil | Kanal | Status akses |
|---|----------|--------------------------|-------|--------------|
| 1 | `zffWRKPGsSE` | Game Hungry shark bagian 1 \| Tutorial Scratch | Kelas Jauh | Metadata/judul via YouTube oEmbed. Isi video tidak berhasil ditonton/transkrip tidak tersedia. |
| 2 | `QeZlPg-28Ns` | Game Hungry Shark Bagian 2 \| Tutorial Scratch | Kelas Jauh | Metadata/judul via YouTube oEmbed. Isi video tidak berhasil ditonton/transkrip tidak tersedia. |
| 3 | `TCzegAqJMpQ` | Game hungry shark bagian 3 \| Tutorial Scratch | Kelas Jauh | Metadata/judul via YouTube oEmbed. Isi video tidak berhasil ditonton/transkrip tidak tersedia. |
| 4 | `5m5IrI1xj4I` | Game hungry shark Bagian 4\|Tutorial Scratch | Kelas Jauh | Metadata/judul via YouTube oEmbed. Isi video tidak berhasil ditonton/transkrip tidak tersedia. |

Tautan: `https://www.youtube.com/watch?v=<ID>`.

## 2. Apa yang benar-benar diketahui

- Keempat video berasal dari kanal yang sama dan merupakan tutorial Scratch berseri tentang pembuatan game “Hungry Shark”.
- Judul menunjukkan pembagian menjadi 4 bagian, sehingga ada perkembangan materi dari bagian 1 sampai 4. **Urutan topiknya tidak diverifikasi.**
- Tidak ada cuplikan, transkrip, atau deskripsi adegan yang berhasil diambil. Karena itu, **tidak ada klaim bahwa fitur-fitur di bawah berasal dari video tersebut.**

## 3. Fitur yang diasumsikan (bukan fakta video)

Dengan persetujuan pengguna, fitur berikut dipakai sebagai **asumsi desain** karena video tidak dapat dibaca:

| Fitur | Status | Alasan pemakaian |
|-------|--------|------------------|
| Hiu dikendalikan dengan tombol panah | Asumsi | Kontrol keyboard umum untuk game Scratch dan mudah diuji otomatis. |
| Makan ikan kecil menambah `score` | Asumsi | Sesuai nama “Hungry Shark” dan pola game arcade makan. |
| Tabrakan dengan predator mengurangi `lives` | Asumsi | Memberi risiko dan kondisi kalah tanpa mekanisme timer yang tidak diverifikasi. |
| `lives = 0` memicu `game-over` | Asumsi | Kondisi kalah sederhana dan deterministik. |
| Spasi mengulang game | Asumsi | Restart cepat untuk pemain dan cocok untuk pengujian. |
| Latar laut, kostum ikan/hiu, efek suara | Asumsi | Dibuat sendiri dengan Python/Pillow dan WAV generator agar tidak bergantung aset video. |

Catatan penting: tabel ini adalah **keputusan implementasi**, bukan ringkasan isi video. Jika video nanti dapat ditonton, fitur di sini perlu diverifikasi ulang dan dokumen ini diperbarui.

## 4. Keputusan desain yang diambil

1. Panggung tetap `480 × 360` (ukuran default Scratch 3).
2. Semua logika gameplay ditulis sebagai blok Scratch asli di dalam `Game_Final.sb3`.
3. Python hanya membuat aset PNG/WAV dan menyusun JSON/SB3; JavaScript di halaman web hanya mengatur iframe, loading, error, fullscreen, dan tombol restart.
4. Player web dibuat dari SB3 yang sama dengan TurboWarp Packager, bukan player palsu berupa gambar.
5. Tidak ada fitur yang diklaim “sesuai tutorial” tanpa bukti tayangan.

## 5. Keterbatasan dan tindak lanjut

- Video belum ditonton langsung; hanya judul dan metadata yang diperoleh melalui endpoint oEmbed YouTube.
- Belum ada verifikasi apakah tutorial aslinya memakai variabel `score`/`lives`, broadcast, atau kontrol berbeda.
- Tindak lanjut yang disarankan: tonton keempat video dengan izin/jaringan yang memadai, catat timestamp mekanik penting, lalu revisi tabel asumsi di atas.

## 6. Kesimpulan

Referensi video hanya dapat dipakai sebagai **penunjuk topik dan seri tutorial**, bukan sebagai sumber detail mekanik. Seluruh detail mekanik dalam game ini dinyatakan sebagai asumsi yang disetujui dan didokumentasikan secara terbuka di sini serta di `GAME_DESIGN.md`.
