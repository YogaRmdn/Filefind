#!/usr/bin/env python3
"""Unduh file dari daftar URL hasil FindFile.

URL dengan spasi / karakter khusus otomatis di-percent-encode agar tidak
terpotong saat dibuka browser atau dikirim lewat aplikasi chat.

Contoh:
    python3 download_files.py riau_file.txt
    python3 download_files.py riau_file.txt -o hasil_unduhan
"""

import argparse
import os
import re
import sys
import time
from urllib.parse import quote, unquote, urlsplit, urlunsplit

import requests
import urllib3

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


def encode_url(url: str) -> str:
    """Normalisasi path/query jadi URL aman (spasi -> %20, & -> %26, dll)."""
    p = urlsplit(url.strip())
    path = quote(unquote(p.path), safe="/-_.~:")
    query = quote(unquote(p.query), safe="=&")
    return urlunsplit((p.scheme, p.netloc, path, query, p.fragment))


def safe_name(url: str, index: int) -> str:
    name = unquote(urlsplit(url).path.rsplit("/", 1)[-1])
    name = re.sub(r"[/\\:*?\"<>|\x00-\x1f]", "_", name).strip()
    return name[:150] or f"file_{index}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Unduh file dari daftar URL (FindFile).")
    ap.add_argument("input", nargs="?", default="riau_file.txt", help="File .txt berisi daftar URL")
    ap.add_argument("-o", "--output", default="downloads", help="Folder tujuan (default: downloads)")
    ap.add_argument("--insecure", action="store_true", help="Abaikan error sertifikat SSL")
    ap.add_argument("--referer", default=None, help="Header Referer (opsional)")
    args = ap.parse_args()

    try:
        lines = [l.strip() for l in open(args.input, encoding="utf-8") if l.strip()]
    except OSError as e:
        print(f"Gagal membaca {args.input}: {e}", file=sys.stderr)
        return 1

    os.makedirs(args.output, exist_ok=True)
    if args.insecure:
        urllib3.disable_warnings()
    verify = not args.insecure

    headers = {"User-Agent": UA}
    if args.referer:
        headers["Referer"] = args.referer

    ok = failed = 0
    ssl_warned = False
    for i, raw in enumerate(lines, 1):
        url = encode_url(raw)
        filename = safe_name(url, i)
        dest = os.path.join(args.output, filename)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            print(f"[{i}/{len(lines)}] LEWATI (sudah ada) {filename}")
            ok += 1
            continue
        try:
            r = None
            cur_verify = verify
            for attempt in range(3):
                try:
                    r = requests.get(url, headers=headers, timeout=30, verify=cur_verify)
                    break
                except requests.exceptions.SSLError:
                    # Situs seperti riau.go.id tidak mengirim intermediate CA,
                    # sehingga verifikasi ketat gagal meski filenya valid.
                    if not ssl_warned:
                        print("! SSLError: rantai sertifikat server tidak lengkap -> ulang dengan verify=False")
                        ssl_warned = True
                    urllib3.disable_warnings()
                    cur_verify = False
                except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                    if attempt < 2:
                        time.sleep(1)
                        continue
                    raise
            if r.status_code != 200:
                print(f"[{i}/{len(lines)}] HTTP {r.status_code} {filename}")
                failed += 1
                continue
            with open(dest, "wb") as f:
                f.write(r.content)
            print(f"[{i}/{len(lines)}] OK {len(r.content):,} B  {filename}")
            ok += 1
        except requests.RequestException as e:
            print(f"[{i}/{len(lines)}] ERROR {type(e).__name__}: {filename}")
            failed += 1

    print(f"\nSelesai: {ok} berhasil, {failed} gagal. Folder: {args.output}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
