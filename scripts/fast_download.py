#!/usr/bin/env python3
"""Accelerated multi-connection downloader for AI agents (aria2c backend).

Features:
  * Probe the URL first (size / Accept-Ranges / filename) and tell you whether
    multi-connection download will actually help.
  * Launch aria2c with segmented HTTP Range downloads (default 16 connections).
  * Live progress in the terminal (aria2 prints a status line every second).
  * Resume (-c), retry, and built-in checksum verification.

Examples:
  python fast_download.py --dry-run https://example.com/file.zip
  python fast_download.py https://example.com/file.zip -o D:/downloads
  python fast_download.py https://example.com/a.exe -o D:/downloads --checksum sha256=ABCD...
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) fast-download/1.0"


def human(n):
    if n is None:
        return "unknown"
    n = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return f"{n:.1f} {u}" if u != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} TB"


def find_aria2(explicit=None):
    for c in (explicit, os.environ.get("ARIA2C"), shutil.which("aria2c")):
        if c and Path(c).is_file():
            return str(Path(c).resolve())
    return None


def _filename_from_cd(cd):
    if not cd:
        return None
    m = re.search(r"filename\*\s*=\s*(?:UTF-8''|utf-8'')([^;]+)", cd)
    if m:
        return urllib.parse.unquote(m.group(1).strip().strip('"'))
    m = re.search(r'filename\s*=\s*"?([^";]+)"?', cd)
    if m:
        return urllib.parse.unquote(m.group(1).strip())
    return None


def probe(url, timeout=20):
    """Return dict with status, length, ranges, filename, ctype. Never raises."""
    info = {"url": url, "status": None, "length": None, "ranges": None,
            "filename": None, "ctype": None, "error": None}
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
            if method == "GET":
                req.add_header("Range", "bytes=0-0")
            with urllib.request.urlopen(req, timeout=timeout) as r:
                h = r.headers
                info["status"] = getattr(r, "status", r.getcode())
                cl = h.get("Content-Length")
                try:
                    cl = int(cl) if cl is not None else None
                except ValueError:
                    cl = None
                if method == "GET" and info["status"] == 206 and cl is not None:
                    # partial response: total size is in Content-Range
                    cr = h.get("Content-Range", "")
                    m = re.search(r"/(\d+)$", cr)
                    if m:
                        cl = int(m.group(1))
                    info["ranges"] = "bytes"
                elif method == "HEAD":
                    info["ranges"] = h.get("Accept-Ranges")
                info["length"] = cl
                info["filename"] = _filename_from_cd(h.get("Content-Disposition"))
                info["ctype"] = h.get("Content-Type")
                info["error"] = None
                return info
        except Exception as exc:  # try GET fallback after a failed HEAD
            info["error"] = f"{type(exc).__name__}: {exc}"
    return info


def print_probe(info):
    print("=== PROBE ===")
    print(f"url          : {info['url']}")
    print(f"http status  : {info['status']}" if info["status"] else f"http status  : FAILED ({info['error']})")
    if info["status"]:
        print(f"content-type : {info['ctype']}")
        print(f"size         : {human(info['length'])}" + (f" ({info['length']} bytes)" if info["length"] is not None else " (not reported)"))
        print(f"accept-ranges: {info['ranges']}")
        print(f"filename     : {info['filename']}")
        if str(info["ranges"]).lower() != "bytes":
            print("NOTE: server does not advertise byte ranges -> parallel chunks will NOT speed this up; download will fall back to a single connection.")


def normalize_checksum(raw):
    """aria2 wants e.g. sha-256=<HEX>; accept sha256=..., sha1=..., md5=... too."""
    if not raw:
        return raw
    algo, sep, digest = raw.partition("=")
    if not sep or not digest.strip():
        raise SystemExit(f"ERROR: --checksum must look like sha256=<hex>, got: {raw!r}")
    algo = algo.strip().lower().replace("_", "-")
    algo = {"sha256": "sha-256", "sha512": "sha-512", "sha1": "sha-1", "sha256sum": "sha-256"}.get(algo, algo)
    if algo not in ("md5", "sha-1", "sha-224", "sha-256", "sha-384", "sha-512"):
        raise SystemExit(f"ERROR: unsupported checksum algorithm: {algo!r}")
    return f"{algo}={digest.strip().upper()}"


def pick_name(url, info, out_opt):
    if out_opt:
        return out_opt
    fn = info.get("filename")
    if not fn:
        path = urllib.parse.urlparse(url).path
        fn = urllib.parse.unquote(Path(path).name) or "download.bin"
    return re.sub(r'[<>:"/\\|?*]', "_", fn)


def build_cmd(aria2, url, dirpath, filename, args):
    cmd = [
        aria2, url,
        "-d", str(dirpath),
        "-o", filename,
        "-x", str(args.connections),
        "-s", str(args.split),
        "-k", args.min_split,
        "-c",
        "--file-allocation=none",
        "--auto-file-renaming=false",
        "--max-tries=5",
        "--retry-wait=2",
        "--connect-timeout=15",
        "--timeout=30",
        "--console-log-level=warn",
        "--summary-interval=1",
    ]
    if args.max_download_limit:
        cmd.append(f"--max-download-limit={args.max_download_limit}")
    if args.lowest_speed_limit and args.lowest_speed_limit != "0":
        cmd.append(f"--lowest-speed-limit={args.lowest_speed_limit}")
    if args.checksum:
        cmd.append(f"--checksum={args.checksum}")
    if args.proxy:
        cmd.append(f"--all-proxy={args.proxy}")
    return cmd


def finish_summary(status, path, size, elapsed, checksum, error=None):
    avg = (size / elapsed) if (size and elapsed) else None
    print("=== RESULT ===")
    print(f"status   : {status}")
    print(f"file     : {path}")
    if size is not None:
        print(f"size     : {human(size)} ({size} bytes)")
    print(f"elapsed  : {elapsed:.1f} s")
    print(f"avg speed: {human(avg) + '/s' if avg else 'n/a'}")
    if checksum:
        print(f"checksum : {checksum}" + (" -> verified by aria2 (OK)" if status == "complete" else ""))
    if error:
        print(f"error    : {error}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Accelerated multi-connection downloader (aria2c)")
    ap.add_argument("url", help="URL to download")
    ap.add_argument("-o", "--dir", default=".", help="Output directory (default: current directory)")
    ap.add_argument("--out", default=None, help="Output filename (default: from Content-Disposition / URL)")
    ap.add_argument("-x", "--connections", type=int, default=16, help="Connections per server (aria2 max 16, default 16)")
    ap.add_argument("-s", "--split", type=int, default=None, help="Number of splits (default: same as --connections)")
    ap.add_argument("-k", "--min-split", default="1M", help="Minimum split size in 1M-1024M, e.g. 1M (default 1M)")
    ap.add_argument("--checksum", default=None, help="Expected checksum, e.g. sha256=<hex> or md5=<hex>")
    ap.add_argument("--aria2", default=None, help="Path to aria2c executable")
    ap.add_argument("--max-download-limit", default=None, help="Optional speed cap, e.g. 5M (for polite downloads)")
    ap.add_argument("--proxy", default=None, help="Proxy URL for aria2, e.g. http://127.0.0.1:7890 (maps to --all-proxy)")
    ap.add_argument("--lowest-speed-limit", default="0", help="Abort a connection slower than this, e.g. 10K. Off by default (0): per-connection thresholds kill segmented downloads on slow hosts")
    ap.add_argument("--dry-run", action="store_true", help="Only probe the URL and print server capabilities")
    args = ap.parse_args(argv)
    if args.split is None:
        args.split = args.connections
    args.checksum = normalize_checksum(args.checksum)

    info = probe(args.url)
    print_probe(info)
    if args.dry_run:
        return 0
    if info["status"] is None:
        print("ERROR: URL probe failed; check the URL / network and retry.", file=sys.stderr)
        return 1

    aria2 = find_aria2(args.aria2)
    if not aria2:
        print("ERROR: aria2c not found. Install it (see references/install-aria2.md) or pass --aria2 <path>.", file=sys.stderr)
        return 1

    filename = pick_name(args.url, info, args.out)
    dirpath = Path(args.dir).expanduser().resolve()
    dirpath.mkdir(parents=True, exist_ok=True)
    cmd = build_cmd(aria2, args.url, dirpath, filename, args)

    t0 = time.perf_counter()
    rc = subprocess.run(cmd).returncode
    elapsed = time.perf_counter() - t0
    p = dirpath / filename
    size = p.stat().st_size if p.is_file() else None
    status = "complete" if rc == 0 else "error"
    finish_summary(status, str(p), size, elapsed, args.checksum,
                   None if rc == 0 else f"aria2 exit code {rc}")
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main())