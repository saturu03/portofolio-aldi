# Laporan Pengujian — Hungry Shark

**Tanggal pengujian akhir:** 29 November 2026  
**Build yang diuji:** `output/Game_Final.sb3` → `public/games/hungry-shark/player/index.html`  
**Status akhir:** Semua pemeriksaan otomatis lolos (`node test_browser.js` exit code `0`).

## 1. Lingkungan

| Komponen | Versi/keterangan |
|----------|------------------|
| Sistem operasi | Windows |
| Python | 3.12 (Pillow terpasang) |
| Node.js | 23.6.1 |
| Browser | Google Chrome, `C:\Program Files\Google\Chrome\Application\chrome.exe`, headless melalui `playwright-core` |
| Server statis | `python -m http.server 8765 --bind 127.0.0.1` |
| Base URL uji | `http://127.0.0.1:8765` |
| Packager | `@turbowarp/packager` 3.14.0 |

## 2. Perintah yang dijalankan

Dari `game-development/hungry-shark`:

```powershell
python generator/build_sb3.py
python tests/validate_sb3.py
```

Dari `tools`:

```powershell
npm run build
node test_browser.js
```

Hasil build akhir:

```text
Wrote ...\output\Game_Final.sb3 (113594 bytes)
Targets: 5, assets: 9

SB3 VALIDATION PASSED
 - targets: 5
 - blocks: 155
 - assets: 9
 - monitors: 2

Player written: ...\public\games\hungry-shark\player\index.html (1981142 bytes)
SB3 copy written: ...\public\games\hungry-shark\Game_Final.sb3
```

## 3. Cakupan 10 fase

| # | Fase | Bukti | Status |
|---|------|-------|--------|
| 1 | Analisis referensi video | 4 judul berhasil diambil via YouTube oEmbed (`zffWRKPGsSE`, `QeZlPg-28Ns`, `TCzegAqJMpQ`, `5m5IrI1xj4I`). Isi/transkrip tidak tersedia. | Selesai dengan keterbatasan; dicatat di `VIDEO_ANALYSIS.md` |
| 2 | Desain game | `GAME_DESIGN.md` berisi target, variabel, broadcast, alur, aset, dan batasan. | Lulus |
| 3 | Pembuatan aset | 9 file PNG/WAV dihasilkan generator. | Lulus |
| 4 | Scripting Scratch | 155 blok native pada 5 target; tidak ada logika gameplay di JS. | Lulus |
| 5 | Validasi struktur SB3 | `validate_sb3.py` lolos: 5 target, 155 blok, 9 aset, 2 monitor. | Lulus |
| 6 | Packaging TurboWarp | `package_sb3.js` menghasilkan HTML 1.981.142 byte dan menyalin SB3 113.594 byte. | Lulus |
| 7 | Integrasi portfolio | `/index.html`, `/portfolio.html`, `/about.html`, `/service.html`, `/contact.html` → `200`; rute game, portal berita, dan 5 halaman artikel → `200`; kartu game (`1`), kartu portal NEWS TODAY (`1`), dan 5 tautan baca selengkapnya sesuai kategori ditemukan. | Lulus |
| 8 | UI player & iframe | Canvas Scratch terpasang sebelum dan sesudah start; overlay launch diklik; green flag diklik; judul player `Hungry Shark`; fullscreen didukung; unduhan SB3 `200` dan 113.594 byte. | Lulus |
| 9 | Interaksi gameplay | Panah kanan menggerakkan Shark; skor `0 → 1` setelah memakan Fish A; nyawa `3 → 2` setelah predator; Shark tersembunyi saat kalah; Spasi mengembalikan `score=0`, `lives=3`, Shark tampil. | Lulus |
| 10 | Dokumentasi & pengulangan build | Tiga dokumen dibuat dan build akhir dijalankan ulang secara berurutan dari generator hingga browser test. | Lulus |

## 4. Hasil `node test_browser.js` (run akhir)

```json
{
  "results": {
    "/index.html": 200,
    "/portfolio.html": 200,
    "/about.html": 200,
    "/service.html": 200,
    "/contact.html": 200,
    "/website-berita/index.html": 200,
    "/website-berita/nasional.html": 200,
    "/website-berita/teknologi.html": 200,
    "/website-berita/pendidikan.html": 200,
    "/website-berita/olahraga.html": 200,
    "/website-berita/hiburan.html": 200,
    "gameRoute": 200,
    "portfolioCard": 1,
    "newsPortfolioCard": 1,
    "newsReadMoreLinks": [
      "nasional.html",
      "teknologi.html",
      "pendidikan.html",
      "olahraga.html",
      "hiburan.html"
    ],
    "articleParagraphs": {
      "nasional": 4,
      "teknologi": 4,
      "pendidikan": 4,
      "olahraga": 4,
      "hiburan": 4
    },
    "canvas": 1,
    "launchClicked": true,
    "greenFlagClicked": true,
    "canvasAfterStart": 1,
    "playerTitle": "Hungry Shark",
    "arrowKeyMovedShark": true,
    "scoreAfterEating": 1,
    "livesAfterPredator": 2,
    "sharkVisibleAfterGameOver": false,
    "scoreAfterRestart": 0,
    "livesAfterRestart": 3,
    "sharkVisibleAfterRestart": true,
    "fullscreenSupported": true,
    "downloadStatus": 200,
    "downloadBytes": 113594
  },
  "errors": []
}
```

Screenshot otomatis: `game-development/hungry-shark/tests/browser-smoke.png`.

## 5. Catatan metode pengujian

- Karena keyboard Playwright tidak selalu mencapai iframe, tes memanggil `window.focus()` di dalam frame sebelum menekan panah/Spasi. Ini hanya pembantu otomasi, bukan bagian dari gameplay.
- Untuk memicu jalur tabrakan tanpa bergantung pada gerak ikan acak, tes menempatkan `Fish A`/`Predator` ke koordinat Shark melalui `vm.runtime.targets`. Ini **test harness saja**; tidak ada kode tersebut di game atau halaman.
- Untuk memaksa kondisi kalah, tes menulis `lives = 0` pada variabel Stage. Setelah perbaikan guard `lives > 0`, efek `hit` yang tertunda tidak lagi menimpa `game-over`.
- Pemeriksaan portal memastikan kartu NEWS TODAY menuju `website-berita/index.html`, kelima tombol `Baca Selengkapnya` menuju `nasional.html`, `teknologi.html`, `pendidikan.html`, `olahraga.html`, dan `hiburan.html`, serta tiap halaman artikel memuat 4 paragraf isi.
- `pageerror`, `console.error`, dan respons HTTP ≥ 400 dikumpulkan; semuanya kosong pada run akhir.
- Konfigurasi paket final memakai `compiler.enabled=false`. `turbo=false`; `custom.js` kosong. Opsi `packagedRuntime=false` sempat dicoba tetapi tidak berpengaruh dan tidak dipakai. Percobaan dengan `compiler.enabled=true` menghasilkan `arrowKeyMovedShark=false`, `scoreAfterEating=0`, dan `livesAfterPredator=3`, sehingga dikembalikan ke `false`.

## 6. Masalah yang ditemukan dan diperbaiki

| Masalah | Penyebab | Perbaikan | Verifikasi |
|---------|----------|-----------|------------|
| `lives=3` langsung memicu `game-over`; semua sprite hilang | Blok `operator_equals` dibuat dengan input `NUM1`/`NUM2`; TurboWarp/Scratch VM mengharapkan `OPERAND1`/`OPERAND2`, sehingga perbandingan selalu `true` | Generator diperbaiki; semua `operator_equals`/`gt`/`lt` memakai `OPERAND1`/`OPERAND2` | Skor dan nyawa berubah benar; `errors: []` |
| Shark kadang muncul lagi setelah kalah | Script `hit` melakukan `wait 0.22` lalu `looks_show` tanpa mengecek nyawa | `looks_show` hanya dijalankan jika `lives > 0` | `sharkVisibleAfterGameOver: false` pada run akhir |
| Build dengan compiler TurboWarp aktif gagal gameplay | Kompilator tidak menjalankan input panah dan tabrakan dengan benar pada proyek ini | `compiler.enabled` dikembalikan ke `false`; build ulang | Run akhir: panah `true`, skor `1`, nyawa `2` |
| Error konsol `/favicon.ico` 404 | Tidak ada favicon di root | `favicon.ico` ditambahkan | `errors: []` |

## 7. Batasan yang belum diuji

- Game **tidak dibuka manual di editor Scratch GUI** selama sesi ini. Editability didasarkan pada struktur SB3 yang valid dan fakta bahwa TurboWarp memuat serta menjalankannya.
- Konten video tidak ditonton; hanya metadata/judul yang tersedia (lihat `VIDEO_ANALYSIS.md`).
- Pengujian browser hanya pada Chrome headless. Tidak ada matriks Safari/Firefox/Edge, dan tidak ada uji sentuh untuk perangkat mobile.
- Audio memerlukan interaksi pengguna pertama sesuai kebijakan autoplay browser; ini sudah diakomodasi dengan klik overlay launch/green flag pada tes.
- Situs diuji lewat server statis lokal pada port 8765; hosting produksi dengan struktur path yang sama belum diuji.

## 8. Kesimpulan

Build akhir lolos seluruh pemeriksaan yang dijalankan: generator, validator SB3, packaging TurboWarp, halaman portfolio, iframe/canvas, kontrol, skor, nyawa, game-over, restart, fullscreen, dan unduhan SB3. Tidak ada error konsol atau HTTP yang tercatat. Klaim ini hanya mencakup pengujian yang benar-benar dijalankan seperti dirinci di atas.
