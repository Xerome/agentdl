# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `curl: (28) Failed to connect to github.com:443 after 21000 ms` | Direct connection to `github.com` is flaky on some networks (it failed twice during testing, while `codeload.github.com` worked) | Retry once; for repo archives fetch `https://codeload.github.com/<owner>/<repo>/zip/refs/heads/<branch>` directly; if direct stays slow or unreachable, prepend a trusted mirror prefix to the URL |
| Mirror returns `429 Too Many Requests` | Mirror rate limit | Back off (sleep 30-60 s), retry once; or try direct; never hammer the mirror in a loop |
| aria2 stops with `errorCode=5 Too slow Downloading speed: 29276 <= 51200(B/s)` | `--lowest-speed-limit` is applied **per connection**, so with 16 connections a perfectly healthy download can lose chunks | Leave `--lowest-speed-limit` off (default `0` in `fast_download.py`); if you need a stall cutoff use `--lowest-speed-limit 5K` |
| Server has no `Accept-Ranges: bytes` | File is streamed / generated on the fly (e.g. GitHub codeload zip) | Multi-connection will not help; aria2 falls back to a single connection. Accept it or fetch from a mirror with better peering |
| `aria2 exit code 32` | Checksum validation failed | Re-download; compare against the checksum published by the official source, not a mirror's copy |
| `aria2 exit code 28` | Bad aria2 option (e.g. `--checksum=sha256=...`) | aria2 wants `sha-256=<HEX>`; `fast_download.py` normalizes `sha256=`, `sha1=`, `md5=` automatically |
| Download resumes from zero after interruption | `-c` missing, or the partial `.aria2` control file was deleted | Always keep `-c` and the `*.aria2` file until the download completes |
| Need to go through a local proxy | aria2 ignores `HTTP_PROXY` env in some setups | Pass `--proxy http://127.0.0.1:7890` to `fast_download.py` (maps to `--all-proxy`) |

## Quick manual fallback (no script)

```bash
aria2c -x16 -s16 -k1M -c --file-allocation=none --max-tries=5 --retry-wait=2 \
  --timeout=30 --summary-interval=1 --checksum=sha-256=<HEX> -d <dir> -o <file> <URL>
```

```bash
curl -L --retry 3 --retry-delay 3 -C - -o <file> <URL>     # single connection fallback
```

For GitHub repos: `git clone --depth 1 <url>` (direct) or download the codeload zip and extract with
`tar -xf`; see `references/benchmarks.md` for the measured trade-off. If direct is slow, a mirror can
be used for file downloads.
