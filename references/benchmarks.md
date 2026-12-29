# Benchmarks (measured 2026-12-29, Windows, no proxy env)

Environment: Windows, PowerShell, curl 8.21, aria2 1.37.0, git 2.56.1, Python 3.13.
All numbers come from real downloads, not estimates (except where marked "projected").

## 1. Large release file: jadx 110.8 MB zip

| Method | Time | Avg speed | Notes |
|---|---|---|---|
| `curl` single connection (first 12 s sample) | 12 s → 2.87 MB | 233 KB/s | projected ~8.3 min for the full 110.8 MB |
| `aria2c -x16 -s16 -k1M -c` | 27.2 s | 4.07 MB/s | peak 11.7 MB/s; ~17x faster than curl |

## 2. Large binary: CUDA 13.5.0 Windows installer, 2.65 GB

URL: `https://developer.download.nvidia.com/compute/cuda/13.5.0/local_installers/cuda_13.5.0_windows_x86_64.exe`
Expected MD5: `7EDD4D268E61571E06FE13ACB676CE0D` (from NVIDIA `md5sum.txt`)

| Method | Time | Avg speed | Notes |
|---|---|---|---|
| `aria2c -x16 -s16 -k1M -c --checksum=md5=<MD5>` | 101.2 s | 26.9 MB/s | peak 42-44 MB/s, 16 connections, MD5 verified OK |

## 3. GitHub repository: clone vs zip (ComfyUI, master, 1423 files)

Zip URL (codeload is the real endpoint behind `/archive/refs/heads/master.zip`):
`https://codeload.github.com/comfyanonymous/ComfyUI/zip/refs/heads/master` — 13.4 MB, no
`Content-Length`, no `Accept-Ranges` (streamed, cannot be segmented by aria2).

| Route | Method | Time | Notes |
|---|---|---|---|
| Direct | `git clone --depth 1` | **4.6 s** | total 64.4 MB on disk, `.git` 13.2 MB |
| Direct | zip download (curl) | 3.3 s | 13.4 MB (4.37 MB/s) |
| Direct | zip + `tar -xf` extract | **4.7 s total** | extract 1.4 s |
| Direct | zip + PowerShell `Expand-Archive` | 14.7 s total | extract 11.4 s — 8x slower than tar |
| Via a mirror | zip download (curl) | **29.6 s** | extract adds 1.4 s → ~31 s |
| Via a mirror | `git clone --depth 1` | **126.1 s** | only ~13 MB pack but the git smart-HTTP handshake through the mirror is very slow |
| Via a mirror | `git ls-remote` (handshake only) | 18.4 s | direct: 2.0 s |

### Takeaways

1. **Direct and healthy network:** `git clone --depth 1` and zip + `tar -xf` are a tie
   (4.6 s vs 4.7 s). The zip's extra extract step is the only difference; with `tar -xf` it costs ~1.4 s.
2. **Through a mirror:** zip wins by ~4x (29.6 s vs 126.1 s). Mirrors relay static archive streams
   better than git's smart-HTTP negotiation/pack transfer.
3. **Never use plain full `git clone`** for read-only use — it downloads complete history and is much
   larger/slower than `--depth 1`.
4. **Zip has limits:** no `.git` (no `git pull`, no history/branches), no submodules, no Git LFS
   files. Use clone when you need any of those.
5. **Do not try `aria2 -x16` on GitHub archive zips** — no Range support, so it degrades to a single
   stream.
6. **Extraction:** `tar -xf file.zip -C dir` is the fast cross-platform choice (bsdtar is bundled on
   Windows 10+). Avoid `Expand-Archive`.

## 4. Recommended aria2 flags (why)

```
-x16 -s16 -k1M -c --file-allocation=none --auto-file-renaming=false
--max-tries=5 --retry-wait=2 --connect-timeout=15 --timeout=30 --summary-interval=1
```

- `-x16`/`-s16`: 16 parallel connections per server (aria2's maximum) is where the 4-27 MB/s numbers came from.
- `-k1M`: split granularity (default, minimum allowed by aria2).
- `-c`: resume partial files; keep the `.aria2` control file.
- `--file-allocation=none`: avoid slow preallocation on Windows/NTFS.
- `--lowest-speed-limit`: do **not** set by default; it is evaluated per connection and kills healthy
  segmented downloads on slower hosts (observed on python.org FTP: 16 connections each < 50 KB/s).
- `--checksum=sha-256=<HEX>` (or `md5=<HEX>`): aria2 verifies after download and exits non-zero on mismatch.
- `--summary-interval=1`: prints a progress line to the terminal every second so the user can watch speed.
