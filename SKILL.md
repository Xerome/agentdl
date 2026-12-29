---
name: agentdl
description: Use this skill automatically by default whenever the user asks to download any file (installer, archive, model, dataset, ISO, or release asset), fetch or clone a GitHub repository, or whenever a download is slow, stalls, or times out. Downloads fast from the command line, especially on Windows, using aria2c multi-connection Range downloads, terminal progress, checksum verification, mirror fallback when direct is slow, and a measured rule for choosing between git clone --depth 1 and zip + tar. Also use when a download needs resume, retry, or checksum verification, or when deciding whether to clone a repository or download its zip.
---

# agentdl

Downloading files from the internet with a single `curl` connection is often slow — one connection can
be capped at a few hundred KB/s. aria2c splits the file into HTTP Range chunks and downloads them in
parallel (16 connections), with live progress printed in the terminal. Measured speedup: 4-27 MB/s on
this machine. Use this skill instead of plain `curl` for anything larger than a few MB.

## Workflow

1. **Probe the URL first** (size, `accept-ranges`, filename):
   ```
   python scripts/fast_download.py --dry-run <URL>
   ```
   If `accept-ranges` is not `bytes` (GitHub codeload zip streams, dynamically generated files),
   parallel chunks will NOT help — tell the user and use a single-stream download.

2. **Download** (defaults: 16 connections, 1M min split, resume on, retry 5x):
   ```
   python scripts/fast_download.py <URL> -o <output_dir>
   ```
   aria2c prints its own progress line in the terminal every second (percent, speed, connections,
   ETA), so the user can watch it live where the command runs.
   - Add `--checksum sha256=<hex>` (or `md5=<hex>`) whenever the official source publishes a checksum.
   - Useful flags: `-x 16` (aria2 max), `--proxy <url>`, `--max-download-limit 5M`,
     `--aria2 <path>`.
   - The script prints `=== PROBE ===` and `=== RESULT ===` blocks (status, file, size, elapsed,
     avg speed, checksum). Quote those numbers in your reply.

3. **Verify & report**: exit code 0 and `status : complete` (+ `checksum ... verified`) = success.
   On failure read `references/troubleshooting.md` before retrying.

## Defaults that matter (measured — details in references/benchmarks.md)

- `-x16 -s16 -k1M -c --file-allocation=none` — 16 parallel Range connections is where the speedup comes from.
- **Never set `--lowest-speed-limit` by default**: aria2 applies it per connection, so 16 healthy
  connections each below the limit get aborted (`errorCode=5`). If a mirror truly stalls, use `5K`.
- Faster tools on the same link: jadx 110.8 MB — curl 233 KB/s vs aria2 16 connections 27.2 s (4.07 MB/s);
  CUDA installer 2.65 GB — 101.2 s (26.9 MB/s), MD5 verified.
- If direct download is slow or stalls, retry through a trusted mirror (prepend the mirror's prefix to
  the file URL); for GitHub, mirrors are usually much faster for zip/release files than for `git clone`.
- Keep the `.aria2` control file until the download completes; `-c` needs it to resume.

## GitHub repositories: `git clone --depth 1` vs zip + `tar -xf`

Measured on ComfyUI (13.4 MB zip, 1423 files):

| Network path | `git clone --depth 1` | zip + `tar -xf` |
|---|---|---|
| Direct GitHub | 4.6 s | 3.3 s + 1.4 s = 4.7 s |
| Via a mirror | 126.1 s | 29.6 s + 1.4 s = 31 s |

Rules:
- **Only need the files / want to read code** → download the zip and extract with `tar -xf`.
  Direct: `https://codeload.github.com/<owner>/<repo>/zip/refs/heads/<branch>` (or
  `https://github.com/<owner>/<repo>/archive/refs/heads/<branch>.zip`). If direct is slow, prepend a
  trusted mirror prefix.
- **Need git history, branches, submodules, Git LFS, or to push** → `git clone --depth 1 <url>` direct.
  Avoid cloning through a mirror: git smart-HTTP through mirrors is very slow (measured 126 s vs 4.6 s).
- **Never use plain full `git clone`** for reading code — it pulls the whole history.
- **Extract with `tar -xf file.zip -C <dir>`** (bundled on Windows 10+, macOS, Linux).
  Do NOT use PowerShell `Expand-Archive` (11.4 s vs 1.4 s on the same zip).
- GitHub archive zips have no `Accept-Ranges`; `aria2 -x16` cannot accelerate them.
- If direct `github.com:443` times out (flaky), retry; a mirror often works when github.com does not.

## Reference files

- `references/benchmarks.md` — all measured numbers and why each aria2 flag is set.
- `references/troubleshooting.md` — error table (connect timeouts, 429, errorCode 5/28/32, proxy).
- `references/install-aria2.md` — how to install aria2c on Windows, Linux, and macOS.