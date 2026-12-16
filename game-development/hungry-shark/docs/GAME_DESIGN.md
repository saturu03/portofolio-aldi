# Desain Game — Hungry Shark

**Tanggal:** 29 November 2026  
**Format sumber:** Scratch 3.0 (`Game_Final.sb3`)  
**Player web:** TurboWarp Packager HTML, disematkan di `/games/hungry-shark`

## 1. Tujuan dan ruang lingkup

Membuat game arcade bawah laut yang dapat dimainkan langsung dari portfolio statis, dengan seluruh gameplay berupa **blok Scratch asli**. Proyek harus tetap dapat dibuka dan diedit di Scratch, sekaligus punya versi HTML yang benar-benar berjalan di browser.

### Target

- Hiu bergerak dengan tombol panah.
- Memakan dua jenis ikan kecil menambah `score`.
- Tabrakan dengan predator mengurangi `lives`.
- `lives = 0` memicu `game-over`, semua karakter disembunyikan.
- Spasi atau tombol halaman mengulang permulaan.
- Halaman portfolio baru tidak merusak halaman lama.

### Bukan target

- Tidak membuat situs portfolio baru atau mengubah struktur navigasi.
- Tidak menambah backend, routing framework, login, atau database.
- Tidak menulis gameplay dalam JavaScript. JS pada halaman hanya helper UI/iframe.
- Tidak mengklaim detail mekanik berasal dari video tutorial; lihat `VIDEO_ANALYSIS.md`.

## 2. Struktur proyek Scratch

Ukuran panggung: `480 × 360`.

### Target

| Target | Peran | Kostum | Suara | Script utama |
|--------|-------|--------|-------|--------------|
| `Stage` | Pengelola variabel, broadcast awal, cek kalah, suara game over | `ocean` | `gameover` | flag → set `score=0`, `lives=3`, broadcast `start`, forever cek `lives=0`; spasi → reset + broadcast `restart`; saat `game-over` → play sound |
| `Shark` | Karakter pemain | `shark-closed`, `shark-open` | `chomp` | flag/start → posisi tengah, tampil, forever gerak + clamp + costum tutup; `eat` → suara, costum mulut terbuka, wait, tutup; `hit` → hide, wait, tampil hanya jika `lives > 0`; `game-over` → hide; `restart` → broadcast `start` |
| `Fish A` | Ikan makanan, bergerak lambat | `fish-a` | `chomp` | flag → hide; start → posisi/point/show, forever move + bounce + jika menyentuh Shark maka `score+1`, play, broadcast `eat`, hide, wait, random goto, show; cek `lives=0`; `game-over` → hide; `restart` → broadcast `start` |
| `Fish B` | Ikan makanan kedua, lebih cepat | `fish-b` | `chomp` | Sama seperti Fish A dengan kecepatan dan posisi awal berbeda |
| `Predator` | Musuh, bergerak lebih besar | `predator` | `hit` | flag → hide; start → posisi/point/show, forever move + bounce + jika menyentuh Shark maka `lives-1`, play, broadcast `hit`, random goto, wait; cek `lives=0`; `game-over` → hide; `restart` → broadcast `start` |

### Variabel dan broadcast

| Nama | Jenis | Nilai awal | Pemakai |
|------|-------|------------|---------|
| `score` | variabel global | 0 | Stage, Fish A, Fish B, monitor |
| `lives` | variabel global | 3 | Stage, semua sprite, monitor |

| Broadcast | Tujuan |
|-----------|--------|
| `start` | Menyiapkan posisi, kostum, dan thread forever semua karakter |
| `restart` | Menjalankan ulang start setelah spasi/tombol restart |
| `game-over` | Menyembunyikan karakter dan memainkan suara kalah |
| `eat` | Efek makan pada Shark |
| `hit` | Efek terkena predator pada Shark |

### Alur utama

1. Bendera hijau → Stage mengatur ulang variabel dan broadcast `start`.
2. Setiap sprite menerima `start`, muncul, lalu menjalankan `forever` sendiri.
3. Shark membaca `key pressed?` untuk panah, mengubah `x`/`y`, membatasi area, dan menjaga kostum mulut tertutup.
4. Ikan/Predator bergerak, memantul di tepi, dan memakai `touching Shark?`.
5. Jika `lives = 0`, Stage broadcast `game-over`; semua karakter tersembunyi dan suara kalah diputar.
6. Spasi atau tombol **Mainkan / Restart** mengatur ulang `score`, `lives`, lalu broadcast `restart`.

### Catatan implementasi penting

- Blok perbandingan Scratch (`operator_equals`, `operator_lt`, `operator_gt`) memakai input bernama **`OPERAND1`** dan **`OPERAND2`**, bukan `NUM1`/`NUM2`. Generator sudah diperbaiki sesuai konvensi ini.
- Efek muncul kembali pada Shark setelah `hit` kini dijaga oleh `lives > 0`. Ini mencegah Shark tampil lagi setelah `game-over` bila efek `wait` masih berjalan.
- Seluruh logika tetap di blok Scratch; tidak ada pengganti gameplay di JavaScript.

## 3. Aset

Generator Python/Pillow menghasilkan 9 aset:

| File | Jenis | Kegunaan |
|------|-------|----------|
| `assets/backdrops/ocean.png` | PNG | Latar laut 480 × 360 |
| `assets/sprites/shark-closed.png` | PNG | Kostum Shark normal |
| `assets/sprites/shark-open.png` | PNG | Kostum Shark saat makan |
| `assets/sprites/fish-a.png` | PNG | Kostum Fish A |
| `assets/sprites/fish-b.png` | PNG | Kostum Fish B |
| `assets/sprites/predator.png` | PNG | Kostum Predator |
| `assets/sounds/chomp.wav` | WAV | Efek makan |
| `assets/sounds/hit.wav` | WAV | Efek tabrakan predator |
| `assets/sounds/gameover.wav` | WAV | Efek kalah |

Aset dibuat sekali per build dengan generator deterministik, lalu disisipkan ke SB3 berdasarkan MD5.

## 4. Pipeline build yang dapat diulang

```text
generator/scratch_blocks.py  ─┐
generator/build_sb3.py       ─┼─> output/Game_Final.sb3
assets (PNG/WAV)             ─┘
                                  │
                    tests/validate_sb3.py (struktural)
                                  │
                    tools/package_sb3.js (TurboWarp Node API)
                                  │
        public/games/hungry-shark/player/index.html
        public/games/hungry-shark/Game_Final.sb3
                                  │
        games/hungry-shark/index.html + game.css
                                  │
                    portfolio.html (kartu proyek ke-5)
```

Perintah:

```powershell
python generator/build_sb3.py
python tests/validate_sb3.py
# dari folder tools/:
npm run build
node test_browser.js   # dengan server lokal aktif di :8765
```

Konfigurasi packager final: `target=html`, `turbo=false`, `compiler.enabled=false`, panggung `480×360`, kontrol green flag/stop/fullscreen aktif, pause nonaktif, warna tema portfolio. `custom.js` sengaja kosong. Compiler dimatikan karena pengujian membuktikan build dengan compiler aktif gagal menerima input panah dan tabrakan; build dengan compiler nonaktif lolos seluruh uji.

## 5. Integrasi halaman statis

- Rute: `/games/hungry-shark/index.html`.
- Kartu di `portfolio.html` mengarah ke rute tersebut; navbar tidak diubah.
- Halaman memuat `public/games/hungry-shark/player/index.html` melalui iframe `allow="fullscreen; autoplay"`.
- Toolbar: **Mainkan / Restart** dan **Fullscreen**.
- Area game responsif memakai `aspect-ratio: 4/3`; panel kontrol dan informasi menjadi satu kolom pada layar ≤ 768 px.
- Overlay loading muncul sampai iframe `load`; overlay error muncul jika iframe error atau tidak merespons dalam 12 detik.
- Tombol unduh mengarah ke SB3 nyata (`Game_Final.sb3`), bukan player HTML.
- Tombol kembali ke portfolio tersedia.

## 6. Status blok

Build terakhir: **5 target, 155 blok, 9 aset, 2 monitor**. Validator struktural dan seluruh pengujian browser lolos; rinciannya ada di `TEST_REPORT.md`.
