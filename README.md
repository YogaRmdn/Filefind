# FindFile

![version](https://img.shields.io/badge/version-v1.1.0-blue)
![python](https://img.shields.io/badge/python-3.10%2B-yellow)
![license](https://img.shields.io/badge/license-MIT-green)
![platform](https://img.shields.io/badge/platform-linux%20%7C%20macos%20%7C%20windows-lightgrey)

**FindFile** adalah tool CLI berbasis Python untuk *file reconnaissance* pada sebuah website. Cukup beri satu domain, tool akan melakukan crawling rekursif ke seluruh halaman internal lalu mendata semua file yang tersedia — PDF, DOCX, XLSX, arsip, konfigurasi, dan lain-lain — sesuai ekstensi yang kamu pilih.

Antarmuka berwarna penuh dengan banner animasi, progress bar, tabel hasil, dan ringkasan distribusi ekstensi. Tersedia dalam **Bahasa Indonesia** dan **English**.

> by [github.com/YogaRmdn](https://github.com/YogaRmdn)

---

## Daftar Isi

- [Fitur](#fitur)
- [Cara Kerja](#cara-kerja)
- [Persyaratan](#persyaratan)
- [Instalasi](#instalasi)
- [Cara Pakai](#cara-pakai)
- [Opsi Lengkap](#opsi-lengkap)
- [Mode Interaktif](#mode-interaktif)
- [Bahasa](#bahasa)
- [Format Output](#format-output)
- [Contoh Output](#contoh-output)
- [Struktur Proyek](#struktur-proyek)
- [Keterbatasan](#keterbatasan)
- [Etika & Legal](#etika--legal)
- [Lisensi](#lisensi)

---

## Fitur

- **Crawling rekursif** dalam satu domain (BFS, request paralel).
- **Deteksi file berdasarkan ekstensi** dari setiap URL yang ditemukan.
- **Ekstensi fleksibel**: default `pdf, xlsx, docx` (+ doc, xls, ppt, pptx, csv), `--all` untuk ~85 ekstensi umum, atau `-e` untuk daftar sendiri.
- **Encode URL otomatis** (`%20`, `%26`, `%28`, dst) agar link dengan spasi/karakter khusus tidak terpotong saat disalin, plus **perbaikan otomatis URL 404** dengan mencoba versi ter-encode.
- **Ukuran file** diambil otomatis (bisa dimatikan dengan `--no-sizes`).
- **Output full color + animasi**: banner reveal, spinner, progress bar, tabel, bar chart distribusi.
- **Dwibahasa**: Indonesia / English (`-l id`, `-l en`, atau `FINDFILE_LANG`).
- **Simpan hasil** ke TXT / JSON / CSV / Markdown.
- **Tahan gangguan**: timeout, error per-request tidak menghentikan crawl, Ctrl+C tetap menampilkan hasil parsial.
- **Opsional** menghormati `robots.txt`.

---

## Cara Kerja

Alur tool dari input domain sampai hasil akhir:

### 1. Normalisasi target

Domain tanpa skema otomatis diberi `https://`. Jika koneksi HTTPS gagal (misalnya target hanya melayani HTTP), tool mencoba fallback ke `http://` sebelum crawl dimulai. Host hasil redirect dipakai sebagai acuan cakupan crawl.

### 2. Crawling (BFS paralel)

- Halaman dimasukkan ke antrean BFS dengan penanda kedalaman (`depth`).
- Antrean diproses per batch sebanyak `--concurrency` halaman secara paralel (`asyncio` + `aiohttp`).
- Setiap URL dicatat di `visited`/`queued` agar tidak ada halaman yang di-crawl dua kali.
- Crawl berhenti saat antrean habis, `--max-pages` tercapai, atau `--depth` terlampaui.
- Hanya URL dengan host sama yang di-crawl (perbandingan `www.` diabaikan). File dari domain lain hanya dilaporkan bila `--external` dipakai.

### 3. Ekstraksi link

Dari setiap respons HTML, tool mengambil tautan dari:

| Sumber | Atribut |
|--------|---------|
| `a`, `link`, `area` | `href` |
| `script`, `img`, `iframe`, `source`, `video`, `audio`, `embed` | `src` |
| `object` | `data` |
| `form` | `action` |
| `meta http-equiv="refresh"` | `content` (URL=...) |

Semua link di-resolve menjadi URL absolut, fragment (`#...`) dibuang, dan skema non-HTTP (`javascript:`, `mailto:`, `tel:`, `data:`, `vbscript:`) diabaikan. Respons non-HTML tidak ditelusuri lebih lanjut.

Banyak situs menulis `href` dengan spasi atau karakter khusus mentah (mis. `.../APBD 2025.pdf`), yang sering terpotong saat link disalin ke browser/chat. Secara default setiap URL di-encode (`encode_url()`: spasi → `%20`, `&` → `%26`, `(` → `%28`), tanpa meng-encode ganda URL yang sudah aman. Bisa dimatikan lewat `--no-encode` atau menjawab `n` pada prompt interaktif.

### 4. Klasifikasi file vs halaman

Untuk setiap URL:

1. Ekstensi diambil dari path (di-*unquote*, harus alfanumerik, maksimal 10 karakter).
2. Jika ekstensi termasuk daftar target → dicatat sebagai **file ditemukan** dan tidak di-crawl.
3. Jika bukan file → masuk antrean crawl bila masih dalam batas kedalaman dan host.

Karena itu, memakai `--all` (yang memuat `html`) membuat halaman HTML ikut terhitung sebagai file, sehingga crawl berhenti di halaman pertama. Untuk penelusuran situs yang dalam, gunakan daftar ekstensi dokumen.

### 5. Pengambilan ukuran file

Ukuran diambil paralel dengan dua strategi:

1. `HEAD` request → `Content-Length`.
2. Jika gagal/tidak ada, `GET` dengan header `Range: bytes=0-0` → `Content-Range` atau `Content-Length`.

Pada tahap ini juga dilakukan **perbaikan 404**: bila sebuah URL mengembalikan 404, tool mencoba ulang dengan encoding penuh (`%26`, `%28`, `%29`, dst). Jika versi ter-encode berhasil (200), URL di hasil akhir diganti otomatis dan jumlah perbaikan ditampilkan. URL yang tetap 404 dilaporkan sebagai informasi.

File tanpa ukuran yang bisa dipastikan ditampilkan sebagai `-`.

### 6. Penyajian & penyimpanan

- Hasil diurutkan berdasarkan ekstensi lalu nama file.
- Ditampilkan dalam tabel `FOUND FILES` dengan warna per jenis file.
- Panel `SUMMARY` memuat target, jumlah halaman, total file, error, waktu, daftar ekstensi, dan distribusi ekstensi dalam bentuk bar.
- Jika tidak ada file, muncul panel `NO FILES FOUND` beserta saran dan peringatan bila semua request gagal (indikasi blokir 403/WAF).
- Hasil bisa langsung disimpan ke file (lihat [Format Output](#format-output)).

### 7. Penanganan error

- Timeout dan kegagalan koneksi dihitung sebagai error per halaman, crawl lanjut.
- Ctrl+C menghentikan crawl dan tetap menampilkan hasil yang sudah terkumpul.
- `--respect-robots` membaca `robots.txt` lebih dulu dan melewati path yang di-*disallow*.

---

## Persyaratan

- Python **3.10+** (diuji pada Python 3.14).
- Dependensi:

| Paket | Fungsi |
|-------|--------|
| `aiohttp` | HTTP client async & crawling paralel |
| `beautifulsoup4` | Parsing HTML |
| `rich` | Warna, panel, tabel, progress bar, animasi |
| `requests` | Utilitas HTTP tambahan |

---

## Instalasi

```bash
git clone https://github.com/YogaRmdn/Filefind.git
cd Filefind

# (disarankan) virtualenv
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# dependensi
pip install -r requirements.txt

# jadikan executable
chmod +x findfile.py

# jalankan
./findfile.py example.com
```

Opsional — pasang sebagai command global:

```bash
# Linux / macOS
sudo ln -sf "$(pwd)/findfile.py" /usr/local/bin/findfile

# atau di dalam virtualenv aktif
ln -sf "$(pwd)/findfile.py" "$VIRTUAL_ENV/bin/findfile"
```

Setelah itu cukup:

```bash
findfile example.com
```

---

## Cara Pakai

```bash
# mode interaktif (tanpa argumen)
findfile

# target langsung, ekstensi default (pdf, xlsx, docx, doc, xls, ppt, pptx, csv)
findfile example.com

# ekstensi custom
findfile example.com -e pdf,zip,sql,bak

# semua ekstensi umum
findfile example.com --all

# crawl lebih dalam & lebih lebar
findfile example.com --all -d 4 -p 500 -c 20

# target dengan path tertentu
findfile https://example.com/dokumen -e pdf -d 2

# simpan hasil
findfile example.com --all -o hasil.json --format json
findfile example.com -e pdf -o hasil.csv

# simpan URL mentah tanpa encode
findfile example.com --all --no-encode

# paksa encode (default, berguna untuk URL dengan spasi / & / kurung)
findfile example.com --encode

# lebih cepat (tanpa ambil ukuran file)
findfile example.com --all --no-sizes

# sopan ke server: delay antar batch + hormati robots.txt
findfile example.com --all --delay 0.5 --respect-robots

# ikut laporkan file dari domain lain (CDN, dsb)
findfile example.com --all --external

# bahasa English
findfile example.com --all -l en
```

---

## Opsi Lengkap

| Opsi | Default | Keterangan |
|------|---------|------------|
| `domain` | — | Domain atau URL target. Kosong → mode interaktif |
| `-l, --lang` | `id` | Bahasa antarmuka: `id` / `en` |
| `-e, --ext` | `pdf,xlsx,docx,doc,xls,ppt,pptx,csv` | Daftar ekstensi, pisahkan koma |
| `--all` | mati | Cari semua ekstensi file umum |
| `-d, --depth` | `3` | Kedalaman crawl dari halaman awal |
| `-p, --max-pages` | `300` | Batas maksimum halaman di-crawl |
| `-c, --concurrency` | `10` | Jumlah request paralel |
| `-t, --timeout` | `15` | Timeout per request (detik) |
| `--delay` | `0` | Jeda antar batch (detik) |
| `--encode` | aktif | Encode URL otomatis (spasi & karakter khusus → `%20`, `%26`, dll) |
| `--no-encode` | mati | Simpan URL mentah apa adanya dari HTML |
| `--no-sizes` | mati | Lewati pengambilan ukuran file (cek 404 tetap jalan) |
| `--respect-robots` | mati | Patuhi `robots.txt` |
| `--external` | mati | Ikut tampilkan file dari domain lain |
| `-o, --output` | — | Simpan hasil ke file |
| `--format` | `auto` | `auto` / `txt` / `json` / `csv` / `md` |
| `-q, --quiet` | mati | Tanpa banner |
| `--no-banner` | mati | Tanpa banner |
| `--version` | — | Tampilkan versi |
| `-h, --help` | — | Bantuan (ikut bahasa aktif) |

Exit code: `0` sukses/dihentikan pengguna, `1` input tidak valid atau error tak terduga.

---

## Mode Interaktif

Jalankan `findfile` tanpa argumen. Tool akan menanyakan:

1. **Bahasa** — `[1] Indonesia`, `[2] English` (hanya muncul bila `-l` dan `FINDFILE_LANG` belum diset).
2. **Target** — domain atau URL.
3. **Mode ekstensi**:

```
[1] PDF, XLSX, DOCX (default recon)
[2] Semua file (semua ekstensi umum)
[3] Custom (masukkan sendiri, pisahkan koma)
```

3. **Encode URL** — `Lakukan encode URL? (Y/n)`: `y` / Enter → semua URL hasil otomatis di-encode; `n` → URL disimpan mentah (namun URL yang 404 tetap dicoba diperbaiki dengan encode saat pengecekan). Bisa dilewati dengan `--encode` / `--no-encode`.

Setelah crawl selesai, akan ditawari menyimpan hasil (`y/N`), dengan nama file default `findfile_<host>_<timestamp>.txt`.

---

## Bahasa

Tiga cara memilih bahasa, urut prioritas:

```bash
findfile example.com -l en                 # 1. flag CLI
export FINDFILE_LANG=en                    # 2. environment variable
findfile example.com

findfile                                   # 3. menu interaktif (saat tanpa flag & TTY)
```

Semua teks diterjemahkan: pesan awal, progress, tabel ringkasan, panel error, prompt interaktif, pesan simpan, hingga `--help`. Nama kolom tabel (`File`, `Ext`, `Size`, `URL`) dan banner tetap universal.

---

## Format Output

Format ditentukan otomatis dari ekstensi file (kecuali `--format` diberikan eksplisit).

**TXT** — satu URL per baris:

```
https://example.com/dokumen/laporan.pdf
https://example.com/dokumen/data.xlsx
```

**JSON**:

```json
[
  {
    "url": "https://example.com/dokumen/laporan.pdf",
    "ext": "pdf",
    "filename": "laporan.pdf",
    "size": 245760
  }
]
```

**CSV**:

```csv
#,filename,ext,size,url
1,laporan.pdf,pdf,245760,https://example.com/dokumen/laporan.pdf
```

**Markdown** — tabel `# | File | Ext | Size | URL`.

---

## Contoh Output

```
  ███████╗██╗███╗   ██╗██████╗ ███████╗██╗██╗     ███████╗
  ██╔════╝██║████╗  ██║██╔══██╗██╔════╝██║██║     ██╔════╝
  █████╗  ██║██╔██╗ ██║██║  ██║█████╗  ██║██║     █████╗
  ██╔══╝  ██║██║╚██╗██║██║  ██║██╔══╝  ██║██║     ██╔══╝
  ██║     ██║██║ ╚████║██████╔╝██║     ██║███████╗███████╗
  ╚═╝     ╚═╝╚═╝  ╚═══╝╚═════╝ ╚═╝     ╚═╝╚══════╝╚══════╝

                    ✦  WEBSITE FILE RECONNAISSANCE  ✦
                      crawl  •  discover  •  collect
                       v1.1.0   •   by github.com/YogaRmdn

┌─────────────────────────────── ◈  SUMMARY  ◈ ────────────────────────────────┐
│                                                                              │
│  Target          : https://example.com                                       │
│  Halaman di-crawl: 42                                                        │
│  Total file      : 7                                                         │
│  Error           : 1                                                         │
│  Waktu           : 3.84s                                                     │
│  Ekstensi        : docx, pdf, xlsx                                           │
│                                                                              │
│  Distribusi ekstensi:                                                        │
│  PDF    ████████████████████████████  4                                      │
│  DOCX   ██████████████░░░░░░░░░░░░░░  2                                      │
│  XLSX   ██████████████░░░░░░░░░░░░░░  1                                      │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

Selain itu ditampilkan tabel `FOUND FILES` berisi nomor, nama file, ekstensi berwarna, ukuran, dan URL lengkap.

---

## Struktur Proyek

```
Filefind/
├── findfile.py        # seluruh logika tool (CLI, crawler, render, i18n)
├── requirements.txt   # dependensi Python
└── README.md          # dokumentasi ini
```

`findfile.py` disusun dalam beberapa bagian: konstanta & ekstensi, banner, utilitas (normalisasi URL, deteksi ekstensi, ukuran file), `robots.txt`, crawler async, pengambilan ukuran, render hasil, penyimpanan, mode interaktif, dan `main()`.

---

## Keterbatasan

- Hanya menemukan file yang URL-nya muncul di HTML. Konten yang dirender murni oleh JavaScript (SPA) atau dimuat via XHR tidak akan terlihat.
- Tidak mengunduh isi file, hanya mendata URL dan ukurannya.
- Crawl dibatasi satu host; file di CDN/domain lain hanya tampil dengan `--external`.
- Ekstensi diambil dari path URL, jadi file dengan endpoint tanpa ekstensi tidak akan terdeteksi.
- Situs dengan proteksi bot (403/WAF, captcha, rate limit) bisa menghasilkan 0 file — gunakan `--delay`, `--concurrency` lebih kecil, atau `--respect-robots`.

---

## Etika & Legal

Tool ini hanya untuk pengujian keamanan dan pemetaan aset yang **kamu miliki atau kamu punya izin** untuk diuji. Menjalankan recon terhadap situs pihak lain tanpa izin dapat melanggar hukum dan ketentuan layanan. Hormati `robots.txt` dan jangan membebani server target.

---

## Lisensi

MIT License.

---

## Kontribusi

Issue dan pull request terbuka. Untuk perubahan besar, buka issue lebih dulu agar arahnya jelas.

1. Fork repo.
2. Buat branch fitur: `git checkout -b fitur/nama-fitur`.
3. Commit perubahan.
4. Push dan buat pull request.
