#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FindFile - Website File Reconnaissance Tool
===========================================

Crawler rekursif untuk menemukan file yang tersedia di sebuah website
berdasarkan ekstensi (pdf, xlsx, docx, atau custom / semua file).

Dibuat untuk dijalankan di dalam virtualenv /home/whoami/Python-env
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from urllib.parse import quote, urljoin, urlparse, unquote, urlunsplit

import aiohttp
from bs4 import BeautifulSoup
from yarl import URL
from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.live import Live
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

console = Console()

VERSION = "1.1.0"
AUTHOR = "github.com/YogaRmdn"


# ---------------------------------------------------------------------------
# I18N — INDONESIA / ENGLISH
# ---------------------------------------------------------------------------
LANG = "id"

STRINGS: dict[str, dict[str, str]] = {
    "id": {
        "desc": "FindFile - Tool recon file website (crawl & temukan file berdasarkan ekstensi)",
        "target": "Target",
        "ext": "Ekstensi",
        "depth": "Depth",
        "max_pages": "Max pages",
        "concurrency": "Concurrency",
        "pages": "Halaman di-crawl",
        "total": "Total file",
        "errors": "Error",
        "time": "Waktu",
        "ext_list": "Ekstensi",
        "crawl_start": "Memulai crawl...",
        "crawling": "Crawling… {pages} halaman · {files} file",
        "fetch_sizes": "Mengecek URL & mengambil ukuran file...",
        "checking_urls": "Mengecek URL (perbaikan 404)...",
        "size_task": "Ukuran file",
        "size_done": "Ukuran file · {got}/{total} didapat",
        "encode_status": "Encode",
        "encode_prompt": "Lakukan encode URL? (Y/n): ",
        "fixed_404": "↻ {n} URL 404 berhasil diperbaiki dengan encode",
        "still_404": "⚠ {n} URL tetap 404 (file memang tidak ada di server)",
        "found_title": "◈  FOUND FILES  ({n})  ◈",
        "no_files_title": "◈  NO FILES FOUND  ◈",
        "no_files_body": (
            "Tidak ada file yang cocok ditemukan.\n"
            "Situs mungkin memblokir crawler, memakai JS rendering,\n"
            "atau memang tidak memiliki file dengan ekstensi yang dipilih."
        ),
        "no_files_hint": (
            "Coba tambah depth/max-pages, atau pakai [bold]--all[/bold] "
            "atau daftar [bold]-e[/bold] lain."
        ),
        "no_files_blocked": (
            "⚠ Semua request gagal — kemungkinan target memblokir "
            "(403/WAF) atau perlu proxy."
        ),
        "dist": "Distribusi ekstensi:",
        "footer_done": "◈  FindFile · recon selesai  ◈",
        "saved": "Hasil disimpan ke [cyan]{path}[/cyan] ([dim]{fmt}[/dim])",
        "ext_panel_title": "◈  EXTENSIONS  ◈",
        "ext_panel_body": (
            "[bold]Pilih mode pencarian ekstensi:[/bold]\n\n"
            "  [bright_cyan][1][/bright_cyan] PDF, XLSX, DOCX (default recon)\n"
            "  [bright_cyan][2][/bright_cyan] Semua file (semua ekstensi umum)\n"
            "  [bright_cyan][3][/bright_cyan] Custom (masukkan sendiri, pisahkan koma)\n"
        ),
        "ext_custom": "Ekstensi (pisahkan koma): ",
        "target_panel_title": "◈  TARGET  ◈",
        "target_panel_body": (
            "[bold]Masukkan domain / URL target[/bold]\n"
            "[dim]contoh: example.com  atau  https://example.com/path[/dim]"
        ),
        "prompt": "└─▶ ",
        "save_prompt": "Simpan hasil ke file? (y/N): ",
        "save_name": "Nama file [{default}]: ",
        "md_title": "# Hasil FindFile",
        "md_total": "Total: {n} file",
        "err_empty_domain": "Domain kosong.",
        "err_invalid_target": "Target tidak valid:",
        "err_invalid_ext": "Ekstensi tidak valid.",
        "stopped_by_user": "Dihentikan oleh pengguna.",
        "stopped": "Dihentikan.",
        "unexpected": "Error tak terduga:",
        "help_lang": "Bahasa tampilan: id (Indonesia) atau en (English)",
        "help_domain": "Domain atau URL target (opsional, interaktif jika kosong)",
        "help_ext": "Ekstensi target, pisahkan koma (contoh: pdf,xlsx,docx)",
        "help_all": "Cari semua ekstensi file umum",
        "help_depth": "Kedalaman crawl (default: 3)",
        "help_max_pages": "Maksimal halaman yang di-crawl (default: 300)",
        "help_concurrency": "Jumlah request paralel (default: 10)",
        "help_timeout": "Timeout per request dalam detik (default: 15)",
        "help_delay": "Delay antar batch dalam detik (default: 0)",
        "help_encode": "Encode URL otomatis (spasi & char khusus -> %%20, %%26, dll; aktif default)",
        "help_no_encode": "Jangan encode URL saat crawl (simpan URL mentah dari HTML)",
        "help_no_sizes": "Jangan ambil ukuran file (lebih cepat)",
        "help_robots": "Hormati robots.txt",
        "help_external": "Ikut tampilkan file dari domain lain (CDN, dsb)",
        "help_output": "Simpan hasil ke file",
        "help_format": "Format output file (default: auto)",
        "help_quiet": "Tanpa banner",
        "help_banner": "Tanpa banner",
    },
    "en": {
        "desc": "FindFile - Website file reconnaissance tool (crawl & discover files by extension)",
        "target": "Target",
        "ext": "Extensions",
        "depth": "Depth",
        "max_pages": "Max pages",
        "concurrency": "Concurrency",
        "pages": "Pages crawled",
        "total": "Total files",
        "errors": "Errors",
        "time": "Time",
        "ext_list": "Extensions",
        "crawl_start": "Starting crawl...",
        "crawling": "Crawling… {pages} pages · {files} files",
        "fetch_sizes": "Checking URLs & fetching file sizes...",
        "checking_urls": "Checking URLs (404 repair)...",
        "size_task": "File sizes",
        "size_done": "File sizes · {got}/{total} resolved",
        "encode_status": "Encode",
        "encode_prompt": "Encode URLs? (Y/n): ",
        "fixed_404": "↻ {n} 404 URL(s) fixed by encoding",
        "still_404": "⚠ {n} URL(s) still return 404 (file missing on server)",
        "found_title": "◈  FOUND FILES  ({n})  ◈",
        "no_files_title": "◈  NO FILES FOUND  ◈",
        "no_files_body": (
            "No matching files were found.\n"
            "The site may block crawlers, rely on JS rendering,\n"
            "or simply has no files with the selected extensions."
        ),
        "no_files_hint": (
            "Try increasing depth/max-pages, or use [bold]--all[/bold] "
            "or a different [bold]-e[/bold] list."
        ),
        "no_files_blocked": (
            "⚠ All requests failed — the target likely blocks the crawler "
            "(403/WAF) or needs a proxy."
        ),
        "dist": "Extension distribution:",
        "footer_done": "◈  FindFile · recon complete  ◈",
        "saved": "Results saved to [cyan]{path}[/cyan] ([dim]{fmt}[/dim])",
        "ext_panel_title": "◈  EXTENSIONS  ◈",
        "ext_panel_body": (
            "[bold]Choose the extension search mode:[/bold]\n\n"
            "  [bright_cyan][1][/bright_cyan] PDF, XLSX, DOCX (default recon)\n"
            "  [bright_cyan][2][/bright_cyan] All files (every common extension)\n"
            "  [bright_cyan][3][/bright_cyan] Custom (type your own, comma separated)\n"
        ),
        "ext_custom": "Extensions (comma separated): ",
        "target_panel_title": "◈  TARGET  ◈",
        "target_panel_body": (
            "[bold]Enter the target domain / URL[/bold]\n"
            "[dim]example: example.com  or  https://example.com/path[/dim]"
        ),
        "prompt": "└─▶ ",
        "save_prompt": "Save results to a file? (y/N): ",
        "save_name": "File name [{default}]: ",
        "md_title": "# FindFile Results",
        "md_total": "Total: {n} files",
        "err_empty_domain": "Domain is empty.",
        "err_invalid_target": "Invalid target:",
        "err_invalid_ext": "Invalid extension.",
        "stopped_by_user": "Stopped by user.",
        "stopped": "Stopped.",
        "unexpected": "Unexpected error:",
        "help_lang": "Interface language: id (Indonesian) or en (English)",
        "help_domain": "Target domain or URL (optional, interactive when empty)",
        "help_ext": "Target extensions, comma separated (e.g. pdf,xlsx,docx)",
        "help_all": "Search every common file extension",
        "help_depth": "Crawl depth (default: 3)",
        "help_max_pages": "Maximum pages to crawl (default: 300)",
        "help_concurrency": "Number of parallel requests (default: 10)",
        "help_timeout": "Timeout per request in seconds (default: 15)",
        "help_delay": "Delay between batches in seconds (default: 0)",
        "help_encode": "Auto-encode URLs (spaces & special chars -> %%20, %%26, etc; on by default)",
        "help_no_encode": "Do not encode URLs while crawling (keep raw HTML URLs)",
        "help_no_sizes": "Skip file size lookup (faster)",
        "help_robots": "Respect robots.txt",
        "help_external": "Also list files from other domains (CDN, etc.)",
        "help_output": "Save results to a file",
        "help_format": "Output file format (default: auto)",
        "help_quiet": "No banner",
        "help_banner": "No banner",
    },
}


def t(key: str, **kwargs) -> str:
    """Ambil teks sesuai bahasa aktif (fallback ke Indonesia)."""
    text = STRINGS.get(LANG, STRINGS["id"]).get(key) or STRINGS["id"].get(key, key)
    return text.format(**kwargs) if kwargs else text


def set_lang(lang: str) -> None:
    global LANG
    if lang in STRINGS:
        LANG = lang

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 FindFile/1.0"
)

# ---------------------------------------------------------------------------
# EKSTENSI
# ---------------------------------------------------------------------------
DEFAULT_EXTENSIONS = ["pdf", "xlsx", "docx", "doc", "xls", "ppt", "pptx", "csv"]

ALL_EXTENSIONS = {
    # Dokumen
    "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "odt", "ods", "odp",
    "rtf", "txt", "md", "csv", "tsv", "log",
    # Arsip
    "zip", "rar", "7z", "tar", "gz", "bz2", "xz", "tgz", "tbz", "iso", "dmg",
    # Kode / konfigurasi
    "json", "xml", "yaml", "yml", "toml", "ini", "conf", "config", "env",
    "sql", "db", "sqlite", "sqlite3", "bak", "key", "pem", "crt", "cer",
    "p12", "pfx", "ppk", "sh", "bat", "ps1",
    # Web
    "html", "htm", "php", "asp", "aspx", "jsp", "js", "css",
    # Media
    "mp4", "mp3", "avi", "mkv", "mov", "wav", "flac", "png", "jpg", "jpeg",
    "gif", "svg", "webp", "ico", "bmp",
    # Paket / executable
    "exe", "msi", "apk", "deb", "rpm", "jar", "war", "whl", "egg", "bin",
}

EXT_COLORS = {
    "pdf": "bright_red",
    "doc": "bright_blue",
    "docx": "bright_blue",
    "xls": "bright_green",
    "xlsx": "bright_green",
    "ppt": "bright_magenta",
    "pptx": "bright_magenta",
    "zip": "bright_yellow",
    "rar": "bright_yellow",
    "7z": "bright_yellow",
    "sql": "bright_cyan",
    "env": "red",
    "key": "red",
    "pem": "red",
    "bak": "yellow",
    "json": "cyan",
    "xml": "cyan",
    "csv": "green",
}


def ext_color(ext: str) -> str:
    return EXT_COLORS.get(ext.lower(), "white")


# ---------------------------------------------------------------------------
# BANNER
# ---------------------------------------------------------------------------
BANNER = """
  ███████╗██╗███╗   ██╗██████╗ ███████╗██╗██╗     ███████╗
  ██╔════╝██║████╗  ██║██╔══██╗██╔════╝██║██║     ██╔════╝
  █████╗  ██║██╔██╗ ██║██║  ██║█████╗  ██║██║     █████╗
  ██╔══╝  ██║██║╚██╗██║██║  ██║██╔══╝  ██║██║     ██╔══╝
  ██║     ██║██║ ╚████║██████╔╝██║     ██║███████╗███████╗
  ╚═╝     ╚═╝╚═╝  ╚═══╝╚═════╝ ╚═╝     ╚═╝╚══════╝╚══════╝
"""

BANNER_COLORS = [
    "bright_cyan",
    "cyan",
    "bright_blue",
    "blue",
    "bright_magenta",
    "magenta",
]

BANNER_LINES = [line.rstrip() for line in BANNER.strip("\n").splitlines()]
BANNER_WIDTH = max(len(line) for line in BANNER_LINES)


def show_banner() -> None:
    """Banner dengan animasi reveal baris per baris."""
    console.print()
    with Live(console=console, refresh_per_second=30, transient=False) as live:
        for i in range(1, len(BANNER_LINES) + 1):
            block = Text()
            for j in range(i):
                if j:
                    block.append("\n")
                block.append(
                    BANNER_LINES[j].ljust(BANNER_WIDTH),
                    style=f"bold {BANNER_COLORS[j % len(BANNER_COLORS)]}",
                )
            live.update(Align.center(block))
            time.sleep(0.045)
    console.print()
    console.print(
        Align.center(
            Text("  ✦  WEBSITE FILE RECONNAISSANCE  ✦  ", style="bold white on bright_cyan")
        )
    )
    console.print(
        Align.center(
            Text("crawl  •  discover  •  collect", style="italic dim bright_magenta")
        )
    )
    console.print(
        Align.center(
            Text(f"v{VERSION}   •   by {AUTHOR}", style="bold dim bright_white")
        )
    )
    console.print()
    console.print(Rule(style="bright_cyan"))
    console.print()


# ---------------------------------------------------------------------------
# UTILITAS
# ---------------------------------------------------------------------------
def encode_url(url: str) -> str:
    """Percent-encode path/query agar spasi & char khusus tidak memutus link.

    Banyak situs menulis href dengan spasi/karakter mentah (mis. `.../APBD 2025.pdf`).
    Browser atau aplikasi chat sering memotong URL tersebut saat disalin, sehingga
    menghasilkan 404 walaupun filenya ada.
    """
    try:
        p = urlparse(url)
        path = quote(unquote(p.path), safe="/-_.~:")
        query = quote(unquote(p.query), safe="=&")
        return urlunsplit((p.scheme, p.netloc, path, query, p.fragment))
    except Exception:
        return url


def normalize_domain(domain: str, encode: bool = True) -> str | None:
    domain = (domain or "").strip()
    if not domain:
        return None
    if not domain.startswith(("http://", "https://")):
        domain = "https://" + domain
    try:
        p = urlparse(domain)
        if not p.netloc:
            return None
        result = domain.rstrip("/")
        return encode_url(result) if encode else result
    except Exception:
        return None


def same_host(url: str, base_host: str) -> bool:
    try:
        netloc = urlparse(url).netloc.lower()
        bh = base_host.lower()
        return netloc == bh or netloc.lstrip("www.") == bh.lstrip("www.")
    except Exception:
        return False


def get_ext(url: str) -> str:
    try:
        path = urlparse(url).path
        name = path.split("/")[-1]
        name = unquote(name)
        if "." in name:
            ext = name.rsplit(".", 1)[-1].lower()
            ext = ext.split("?")[0].split("#")[0]
            # sanity: ext should be alphanumeric
            if ext and ext.isalnum() and len(ext) <= 10:
                return ext
    except Exception:
        pass
    return ""


def human_size(n) -> str:
    if n is None:
        return "-"
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "-"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            if unit == "B":
                return f"{int(n)} {unit}"
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def clean_extensions(raw) -> list[str]:
    out = []
    seen = set()
    for item in raw:
        for part in str(item).split(","):
            e = part.strip().lower().lstrip(".")
            if e and e not in seen:
                seen.add(e)
                out.append(e)
    return out


def is_file_url(url: str, extensions: set[str]) -> bool:
    return get_ext(url) in extensions


# ---------------------------------------------------------------------------
# ROBOTS.TXT (opsional)
# ---------------------------------------------------------------------------
async def fetch_robots(session, base_url: str) -> list[str]:
    disallowed = []
    try:
        robots_url = urljoin(base_url + "/", "robots.txt")
        async with session.get(robots_url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status == 200:
                text = await resp.text(errors="replace")
                for line in text.splitlines():
                    line = line.strip()
                    if line.lower().startswith("disallow:"):
                        path = line.split(":", 1)[1].strip()
                        if path:
                            disallowed.append(path)
    except Exception:
        pass
    return disallowed


def robots_blocked(path: str, disallowed: list[str]) -> bool:
    for d in disallowed:
        if d == "/" :
            return True
        if path.startswith(d):
            return True
    return False


# ---------------------------------------------------------------------------
# CRAWLER
# ---------------------------------------------------------------------------
async def process_page(session, url, timeout, encode_urls: bool = True):
    """Ambil halaman, kembalikan (final_url, daftar_link_absolut, error_or_None)."""
    links = []
    try:
        async with session.get(url, allow_redirects=True, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
            final = str(resp.url)
            ctype = (resp.headers.get("content-type") or "").lower()
            status = resp.status
            if status >= 400:
                return final, links, f"HTTP {status}"
            if "text/html" not in ctype and "application/xhtml" not in ctype:
                # bukan HTML; file sudah terdeteksi dari tautan halaman sebelumnya
                return final, links, None
            text = await resp.text(errors="replace")
    except asyncio.TimeoutError:
        return url, links, "timeout"
    except aiohttp.ClientError as e:
        return url, links, f"conn: {e.__class__.__name__}"
    except Exception as e:
        return url, links, f"err: {e.__class__.__name__}"

    try:
        soup = BeautifulSoup(text, "html.parser")
    except Exception:
        return final, links, "parse error"

    # kumpulkan kandidat link dari berbagai atribut
    attrs_map = [
        ("a", "href"), ("link", "href"), ("area", "href"),
        ("script", "src"), ("img", "src"), ("iframe", "src"),
        ("source", "src"), ("video", "src"), ("audio", "src"),
        ("embed", "src"), ("object", "data"), ("form", "action"),
    ]
    for tag, attr in attrs_map:
        for el in soup.find_all(tag):
            v = el.get(attr)
            if v:
                links.append(v)

    # meta refresh
    for meta in soup.find_all("meta"):
        if meta.get("http-equiv", "").lower() == "refresh":
            content = meta.get("content", "")
            m = re.search(r"url\s*=\s*(.+)", content, re.I)
            if m:
                links.append(m.group(1).strip().strip("\"'"))

    resolved = []
    for h in links:
        h = h.strip()
        if not h or h.startswith(("javascript:", "mailto:", "tel:", "data:", "#", "vbscript:")):
            continue
        try:
            full = urljoin(final, h)
        except Exception:
            continue
        full = full.split("#")[0]
        if not full.startswith(("http://", "https://")):
            continue
        resolved.append(encode_url(full) if encode_urls else full)

    return final, resolved, None


async def resolve_seed(session, seed, timeout):
    """Jika https gagal (mis. target hanya http), fallback ke http."""
    try:
        async with session.get(seed, allow_redirects=True,
                               timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
            return str(resp.url)
    except Exception:
        if seed.startswith("https://"):
            alt = "http://" + seed[len("https://"):]
            try:
                async with session.get(alt, allow_redirects=True,
                                       timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                    return str(resp.url)
            except Exception:
                return seed
        return seed


async def crawl(seed, extensions, max_depth, max_pages, concurrency, timeout,
               delay, respect_robots, allow_external, progress, crawl_task,
               encode_urls: bool = True):
    base_host = urlparse(seed).netloc
    visited: set[str] = set()
    queued: set[str] = {seed}
    queue: list[tuple[str, int]] = [(seed, 0)]
    found: dict[str, str] = {}
    pages_crawled = 0
    errors = 0
    disallowed: list[str] = []

    connector = aiohttp.TCPConnector(limit=concurrency, ssl=False, ttl_dns_cache=300)
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    session_timeout = aiohttp.ClientTimeout(total=timeout + 5)

    async with aiohttp.ClientSession(connector=connector, timeout=session_timeout, headers=headers) as session:
        seed = await resolve_seed(session, seed, timeout)
        base_host = urlparse(seed).netloc
        queue = [(seed, 0)]
        queued = {seed}

        if respect_robots:
            disallowed = await fetch_robots(session, seed)

        progress.update(crawl_task, total=max_pages, completed=0)

        while queue and pages_crawled < max_pages:
            batch: list[tuple[str, int]] = []
            while queue and len(batch) < concurrency and pages_crawled + len(batch) < max_pages:
                url, depth = queue.pop(0)
                if url in visited:
                    continue
                visited.add(url)
                batch.append((url, depth))

            if not batch:
                break

            tasks = [process_page(session, url, timeout, encode_urls) for url, _ in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for (url, depth), res in zip(batch, results):
                pages_crawled += 1
                if isinstance(res, Exception):
                    errors += 1
                    continue
                final, links, err = res
                if err:
                    errors += 1

                for full in links or []:
                    in_scope = same_host(full, base_host)
                    ext = get_ext(full)
                    if ext and ext in extensions:
                        if (in_scope or allow_external) and full not in found:
                            found[full] = ext
                        continue
                    if depth >= max_depth or not in_scope:
                        continue
                    if full in visited or full in queued:
                        continue
                    p = urlparse(full).path or "/"
                    if disallowed and robots_blocked(p, disallowed):
                        continue
                    queued.add(full)
                    if len(queue) < max_pages * 5:
                        queue.append((full, depth + 1))

            progress.update(
                crawl_task, completed=pages_crawled,
                description=t("crawling", pages=pages_crawled, files=len(found)),
            )

            if delay and delay > 0:
                await asyncio.sleep(delay)

    return found, pages_crawled, errors, disallowed


async def fetch_sizes_and_fix(found_urls, concurrency, timeout):
    """Ambil ukuran file sekaligus perbaiki URL yang 404 dengan versi ter-encode.

    Mengembalikan (sizes, replacements, still_404):
      - sizes        : {url_akhir: ukuran_bytes}
      - replacements : {url_lama: url_ter-encode_yang_berhasil}
      - still_404    : jumlah URL yang tetap 404 setelah dicoba di-encode
    """
    sizes = {}
    replacements = {}
    still_404 = 0
    if not found_urls:
        return sizes, replacements, still_404
    connector = aiohttp.TCPConnector(limit=concurrency, ssl=False)
    headers = {"User-Agent": USER_AGENT}
    session_timeout = aiohttp.ClientTimeout(total=timeout + 5)
    async with aiohttp.ClientSession(connector=connector, timeout=session_timeout, headers=headers) as session:
        sem = asyncio.Semaphore(concurrency)

        async def probe(u, strict: bool = False):
            """Cek status + ukuran via HEAD, fallback GET Range: bytes=0-0.

            strict=True memakai `encoded=True` agar `%26`, `%28`, `%20` tidak
            di-decode ulang yarl — ini yang membedakan URL mentah vs ter-encode
            di mata server yang ketat.
            """
            req_timeout = aiohttp.ClientTimeout(total=timeout)
            enc = encode_url(u)
            req_url = URL(enc, encoded=True) if strict else URL(enc)
            try:
                async with session.head(req_url, allow_redirects=True, timeout=req_timeout) as resp:
                    if resp.status == 200:
                        cl = resp.headers.get("content-length")
                        return 200, int(cl) if cl and cl.isdigit() else None
                    if resp.status == 404:
                        return 404, None
            except Exception:
                pass
            try:
                async with session.get(req_url, headers={"Range": "bytes=0-0"}, allow_redirects=True,
                                      timeout=req_timeout) as resp:
                    size = None
                    cr = resp.headers.get("content-range")
                    if cr and "/" in cr:
                        tail = cr.rsplit("/", 1)[-1].strip()
                        if tail.isdigit():
                            size = int(tail)
                    if size is None:
                        cl = resp.headers.get("content-length")
                        if cl and cl.isdigit():
                            size = int(cl)
                    return resp.status, size
            except Exception:
                return 0, None

        async def one(url):
            async with sem:
                status, size = await probe(url)
                if status == 404:
                    # coba ulang dengan encoding penuh (%26, %28, %29, ...)
                    status2, size2 = await probe(url, strict=True)
                    if 200 <= status2 < 400:
                        enc = encode_url(url)
                        return url, (enc if enc != url else None), size2, None
                    return url, None, None, 404
                return url, None, size, None

        tasks = [one(u) for u in found_urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for r in results:
            if isinstance(r, Exception):
                continue
            old, new, size, err = r
            url = new or old
            if new:
                replacements[old] = new
            if err == 404:
                still_404 += 1
            elif size is not None:
                sizes[url] = size
    return sizes, replacements, still_404


# ---------------------------------------------------------------------------
# RENDER HASIL
# ---------------------------------------------------------------------------
def kv(label: str, value, style: str = "cyan", width: int = 16) -> str:
    """Baris label : value yang rata untuk panel."""
    return f"[bold white]{label:<{width}}[/bold white]: [{style}]{value}[/{style}]"


def render_results(found, sizes, seed, pages_crawled, errors, elapsed, extensions):
    console.print()
    console.print(Rule(style="bright_cyan"))
    console.print()

    if not found:
        stats = (
            kv(t("target"), seed) + "\n"
            + kv(t("pages"), pages_crawled) + "\n"
            + kv(t("errors"), errors, "yellow") + "\n"
            + kv(t("time"), f"{elapsed:.2f}s") + "\n\n"
            + t("no_files_body") + "\n"
            + t("no_files_hint")
        )
        if pages_crawled and errors >= pages_crawled:
            stats += "\n\n[bold red]" + t("no_files_blocked") + "[/bold red]"
        console.print(
            Panel(
                Text.from_markup(stats),
                title=f"[bold red]{t('no_files_title')}[/bold red]",
                border_style="red",
                padding=(1, 2),
            )
        )
        console.print()
        return

    # urutkan: ekstensi lalu nama file
    items = sorted(found.items(), key=lambda kv: (kv[1], kv[0].lower()))

    table = Table(
        title=t("found_title", n=len(items)),
        box=box.ROUNDED,
        border_style="bright_cyan",
        header_style="bold bright_white on bright_cyan",
        title_style="bold bright_cyan",
        show_lines=False,
        expand=True,
    )
    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("File", style="bold white", overflow="fold")
    table.add_column("Ext", width=7, justify="center")
    table.add_column("Size", width=10, justify="right")
    table.add_column("URL", style="dim cyan", overflow="fold")

    for i, (url, ext) in enumerate(items, 1):
        name = unquote(urlparse(url).path.split("/")[-1] or url)
        size = human_size(sizes.get(url))
        table.add_row(
            str(i),
            name,
            Text(ext.upper(), style=f"bold {ext_color(ext)}"),
            size,
            url,
        )

    console.print(table)
    console.print()

    # ringkasan per ekstensi
    counter = Counter(found.values())
    summary_lines = []
    maxc = max(counter.values()) if counter else 1
    for ext, cnt in sorted(counter.items(), key=lambda x: (-x[1], x[0])):
        bar_len = int((cnt / maxc) * 28)
        bar = "█" * bar_len + "░" * (28 - bar_len)
        summary_lines.append(
            f"[bold {ext_color(ext)}]{ext.upper():<6}[/bold {ext_color(ext)}] "
            f"[{ext_color(ext)}]{bar}[/{ext_color(ext)}]  {cnt}"
        )

    summary_text = "\n".join(summary_lines) if summary_lines else "-"

    info = (
        kv(t("target"), seed) + "\n"
        + kv(t("pages"), pages_crawled) + "\n"
        + kv(t("total"), f"[bold green]{len(found)}[/bold green]") + "\n"
        + kv(t("errors"), errors, "yellow") + "\n"
        + kv(t("time"), f"{elapsed:.2f}s") + "\n"
        + kv(t("ext_list"), f"[dim]{', '.join(sorted(extensions))}[/dim]")
    )

    console.print(
        Panel(
            Text.from_markup(info + "\n\n" + f"[bold]{t('dist')}[/bold]\n" + summary_text),
            title="[bold bright_cyan]◈  SUMMARY  ◈[/bold bright_cyan]",
            border_style="bright_cyan",
            padding=(1, 2),
        )
    )
    console.print()
    console.print(
        Align.center(Text(t("footer_done"), style="bold dim bright_white"))
    )
    console.print()


def save_results(found, sizes, path, fmt):
    items = sorted(found.items(), key=lambda kv: (kv[1], kv[0].lower()))
    if fmt == "auto":
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        fmt = ext if ext in ("txt", "json", "csv", "md") else "txt"

    if fmt == "json":
        data = [
            {"url": u, "ext": e, "filename": unquote(urlparse(u).path.split("/")[-1]), "size": sizes.get(u)}
            for u, e in items
        ]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    elif fmt == "csv":
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["#", "filename", "ext", "size", "url"])
            for i, (u, e) in enumerate(items, 1):
                w.writerow([i, unquote(urlparse(u).path.split("/")[-1]), e, sizes.get(u), u])
    elif fmt == "md":
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"{t('md_title')}\n\n")
            f.write(f"{t('md_total', n=len(items))}\n\n")
            f.write("| # | File | Ext | Size | URL |\n|---|------|-----|------|-----|\n")
            for i, (u, e) in enumerate(items, 1):
                f.write(f"| {i} | {unquote(urlparse(u).path.split('/')[-1])} | {e} | {human_size(sizes.get(u))} | {u} |\n")
    else:
        with open(path, "w", encoding="utf-8") as f:
            for u, e in items:
                f.write(f"{u}\n")
    console.print(f"[bold green]✓[/bold green] {t('saved', path=path, fmt=fmt)}")


# ---------------------------------------------------------------------------
# INTERAKTIF
# ---------------------------------------------------------------------------
def ask(prompt_key: str) -> str:
    try:
        return console.input(f"[bold bright_cyan]{t('prompt')}[/bold bright_cyan]{t(prompt_key)}").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def choose_language() -> str:
    console.print(Panel(
        "[bold]Pilih bahasa / Select language:[/bold]\n\n"
        "  [bright_cyan][1][/bright_cyan] Bahasa Indonesia\n"
        "  [bright_cyan][2][/bright_cyan] English\n",
        title="[bold bright_cyan]◈  LANGUAGE  ◈[/bold bright_cyan]",
        border_style="bright_cyan",
        padding=(1, 2),
    ))
    try:
        choice = console.input("[bold bright_cyan]└─▶ [/bold bright_cyan]").strip()
    except (EOFError, KeyboardInterrupt):
        choice = "1"
    lang = "en" if choice == "2" else "id"
    set_lang(lang)
    return lang


def interactive_extensions() -> list[str]:
    console.print(Panel(
        t("ext_panel_body"),
        title=f"[bold bright_cyan]{t('ext_panel_title')}[/bold bright_cyan]",
        border_style="bright_cyan",
        padding=(1, 2),
    ))
    choice = ask("prompt") or "1"
    if choice == "2":
        return sorted(ALL_EXTENSIONS)
    if choice == "3":
        raw = ask("ext_custom")
        exts = clean_extensions([raw])
        return exts if exts else DEFAULT_EXTENSIONS.copy()
    return DEFAULT_EXTENSIONS.copy()


def interactive_domain() -> str | None:
    console.print(Panel(
        t("target_panel_body"),
        title=f"[bold bright_cyan]{t('target_panel_title')}[/bold bright_cyan]",
        border_style="bright_cyan",
        padding=(1, 2),
    ))
    return ask("prompt") or None


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def detect_lang(argv=None) -> str | None:
    """Baca --lang/-l lebih awal supaya --help ikut diterjemahkan."""
    argv = list(sys.argv[1:] if argv is None else argv)
    val = None
    for i, arg in enumerate(argv):
        if arg in ("-l", "--lang") and i + 1 < len(argv):
            val = argv[i + 1]
        elif arg.startswith("--lang="):
            val = arg.split("=", 1)[1]
    if val is None:
        val = os.environ.get("FINDFILE_LANG")
    val = (val or "").strip().lower()
    return val if val in STRINGS else None


def parse_args():
    p = argparse.ArgumentParser(prog="findfile", description=t("desc"))
    p.add_argument("domain", nargs="?", default=None, help=t("help_domain"))
    p.add_argument("-l", "--lang", choices=["id", "en"], default=None, help=t("help_lang"))
    p.add_argument("-e", "--ext", default=None, help=t("help_ext"))
    p.add_argument("--all", action="store_true", help=t("help_all"))
    p.add_argument("-d", "--depth", type=int, default=3, help=t("help_depth"))
    p.add_argument("-p", "--max-pages", type=int, default=300, help=t("help_max_pages"))
    p.add_argument("-c", "--concurrency", type=int, default=10, help=t("help_concurrency"))
    p.add_argument("-t", "--timeout", type=int, default=15, help=t("help_timeout"))
    p.add_argument("--delay", type=float, default=0.0, help=t("help_delay"))
    p.add_argument("--encode", dest="encode", action="store_true", default=None, help=t("help_encode"))
    p.add_argument("--no-encode", dest="encode", action="store_false", help=t("help_no_encode"))
    p.add_argument("--no-sizes", action="store_true", help=t("help_no_sizes"))
    p.add_argument("--respect-robots", action="store_true", help=t("help_robots"))
    p.add_argument("--external", action="store_true", help=t("help_external"))
    p.add_argument("-o", "--output", default=None, help=t("help_output"))
    p.add_argument("--format", default="auto", choices=["auto", "txt", "json", "csv", "md"], help=t("help_format"))
    p.add_argument("-q", "--quiet", action="store_true", help=t("help_quiet"))
    p.add_argument("--no-banner", action="store_true", help=t("help_banner"))
    p.add_argument("--version", action="version", version=f"FindFile {VERSION}")
    return p.parse_args()


def main():
    detected = detect_lang()
    if detected:
        set_lang(detected)

    args = parse_args()
    if args.lang:
        set_lang(args.lang)

    if not (args.quiet or args.no_banner):
        show_banner()

    # pilih bahasa secara interaktif bila belum ditentukan
    if not args.lang and not detected and not args.quiet and sys.stdin.isatty():
        choose_language()

    # domain
    domain_raw = args.domain
    if not domain_raw and sys.stdin.isatty():
        domain_raw = interactive_domain()
    if not domain_raw:
        console.print(f"[bold red]{t('err_empty_domain')}[/bold red]")
        sys.exit(1)

    # encode URL: flag CLI > prompt interaktif > aktif default (non-TTY)
    if args.encode is None:
        if sys.stdin.isatty() and not args.quiet:
            ans = console.input(f"[bold bright_cyan]{t('encode_prompt')}[/bold bright_cyan]").strip().lower()
            do_encode = ans not in ("n", "no", "tidak", "t")
        else:
            do_encode = True
    else:
        do_encode = args.encode

    if args.encode is None and sys.stdin.isatty() and not args.quiet:
        console.print()

    seed = normalize_domain(domain_raw, encode=do_encode)
    if not seed:
        console.print(f"[bold red]{t('err_invalid_target')}[/bold red] {domain_raw}")
        sys.exit(1)

    # ekstensi
    if args.all:
        extensions = sorted(ALL_EXTENSIONS)
    elif args.ext:
        extensions = clean_extensions([args.ext])
        if not extensions:
            console.print(f"[bold red]{t('err_invalid_ext')}[/bold red]")
            sys.exit(1)
    else:
        if sys.stdin.isatty() and not args.quiet:
            extensions = interactive_extensions()
        else:
            extensions = DEFAULT_EXTENSIONS.copy()

    extensions_set = set(extensions)

    console.print(f"[bold white]{t('target'):<10}[/bold white]: [cyan]{seed}[/cyan]")
    console.print(f"[bold white]{t('ext'):<10}[/bold white]: [cyan]{', '.join(extensions)}[/cyan]")
    console.print(f"[bold white]{t('encode_status'):<10}[/bold white]: "
                  f"[cyan]{'ON' if do_encode else 'OFF'}[/cyan]")
    console.print(f"[bold white]{t('depth')}[/bold white]     : [cyan]{args.depth}[/cyan]   "
                  f"[bold white]{t('max_pages')}[/bold white]: [cyan]{args.max_pages}[/cyan]   "
                  f"[bold white]{t('concurrency')}[/bold white]: [cyan]{args.concurrency}[/cyan]")
    console.print()

    # validasi params
    if args.depth < 1:
        args.depth = 1
    if args.max_pages < 1:
        args.max_pages = 50
    if args.concurrency < 1:
        args.concurrency = 5

    start_time = time.time()

    sizes = {}
    found = {}
    pages_crawled = 0
    errors = 0

    try:
        with Progress(
            SpinnerColumn(spinner_name="dots12", style="bright_cyan"),
            TextColumn("[bold bright_cyan]{task.description}"),
            BarColumn(bar_width=30, style="bright_cyan", complete_style="bright_green"),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
            transient=False,
        ) as progress:
            crawl_task_id = progress.add_task(t("crawl_start"), total=args.max_pages)

            found, pages_crawled, errors, _robots = asyncio.run(
                crawl(
                    seed, extensions_set, args.depth, args.max_pages,
                    args.concurrency, args.timeout, args.delay,
                    args.respect_robots, args.external, progress, crawl_task_id,
                    encode_urls=do_encode,
                )
            )

            # cek status URL + ambil ukuran; URL 404 dicoba ulang dengan encode
            if found:
                progress.update(crawl_task_id,
                                description=t("checking_urls") if args.no_sizes else t("fetch_sizes"))
                size_task = progress.add_task(t("size_task"), total=len(found))
                sizes, replacements, still_404 = asyncio.run(
                    fetch_sizes_and_fix(list(found.keys()), args.concurrency, args.timeout)
                )
                progress.update(
                    size_task, completed=len(found),
                    description=t("size_done", got=len(sizes), total=len(found)),
                )
                if args.no_sizes:
                    sizes = {}
                for old, new in replacements.items():
                    found[new] = found.pop(old)
                if replacements:
                    console.print(f"[bold yellow]{t('fixed_404', n=len(replacements))}[/bold yellow]")
                if still_404:
                    console.print(f"[bold yellow]{t('still_404', n=still_404)}[/bold yellow]")

    except KeyboardInterrupt:
        console.print(f"\n[bold yellow]{t('stopped_by_user')}[/bold yellow]")
        elapsed = time.time() - start_time
        render_results(found, sizes, seed, pages_crawled, errors, elapsed, extensions_set)
        sys.exit(0)

    elapsed = time.time() - start_time

    # render
    render_results(found, sizes, seed, pages_crawled, errors, elapsed, extensions_set)

    # simpan
    if args.output:
        save_results(found, sizes, args.output, args.format)
    elif sys.stdin.isatty():
        try:
            ans = console.input(f"[bold bright_cyan]{t('save_prompt')}[/bold bright_cyan]").strip().lower()
        except (EOFError, KeyboardInterrupt):
            ans = ""
        if ans in ("y", "yes"):
            default_name = f"findfile_{urlparse(seed).netloc}_{int(time.time())}.txt"
            try:
                path = console.input(
                    f"[bold bright_cyan]{t('save_name', default=default_name)}[/bold bright_cyan]"
                ).strip()
            except (EOFError, KeyboardInterrupt):
                path = ""
            if not path:
                path = default_name
            fmt = args.format
            save_results(found, sizes, path, fmt)

    console.print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print(f"\n[bold yellow]{t('stopped')}[/bold yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[bold red]{t('unexpected')}[/bold red] {e}")
        sys.exit(1)
