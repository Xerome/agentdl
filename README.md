# agentdl

An Agent Skill for AI agents: download large files (installers, archives, models, datasets, release
assets) and GitHub repositories fast from the command line — aria2c multi-connection downloads, live
terminal progress, checksum verification, and a measured rule for `git clone --depth 1` vs zip + tar.
See [references/benchmarks.md](references/benchmarks.md) for the measurements.

## Quick install

Requirements: Python 3.9+ and `aria2c` ([install aria2c](references/install-aria2.md)).

**Option A — git clone (recommended)**

```bash
git clone https://github.com/Xerome/agentdl.git <your-skills-dir>/agentdl
```

**Option B — ZIP**

Download the repository ZIP, extract it, and place the folder at `<your-skills-dir>/agentdl`
(the folder must contain `SKILL.md` at its root).

`<your-skills-dir>` is your agent's skills directory (e.g. `~/.claude/skills`). Refresh or restart
your agent, then confirm `agentdl` shows up in the skill list.

## Install with your AI assistant

Send this prompt to your AI assistant:

```
Install the "agentdl" skill from https://github.com/Xerome/agentdl into your skills directory:

1. Put the repo at <your-skills-dir>/agentdl (if git is slow, download the ZIP and extract it there).
   Make sure <your-skills-dir>/agentdl/SKILL.md exists at the root of the folder.
2. Make sure aria2c is installed and on PATH: winget install -e --id aria2.aria2 (Windows),
   brew install aria2 (macOS), or sudo apt install aria2 (Debian/Ubuntu).
3. Confirm the "agentdl" skill is loaded, then use it whenever I ask you to download large files
   or GitHub repositories.
```

## Why

A single `curl` connection when downloading files from the internet is often slow — only a few hundred
KB/s. `aria2c` splits the file into HTTP Range chunks and downloads them in parallel. Measured:

- jadx release zip, 110.8 MB: curl 233 KB/s → aria2 16 connections **27.2 s (4.07 MB/s)**, ~17x faster
- CUDA 13.5.0 Windows installer, 2.65 GB: **101.2 s (26.9 MB/s)**, MD5 verified against NVIDIA's file

## Quick start

```bash
# 1. Check whether the server supports Range (parallel chunks) and how big the file is
python scripts/fast_download.py --dry-run https://example.com/file.zip

# 2. Download with 16 connections; aria2c prints live progress in the terminal
python scripts/fast_download.py https://example.com/file.zip -o D:/downloads

# 3. With official checksum verification (sha256 or md5)
python scripts/fast_download.py https://example.com/file.exe -o D:/downloads --checksum sha256=<hex>
```

If a direct download is slow, prepend a trusted mirror prefix to the file URL and retry.
The script needs `aria2c` on `PATH`, or pass `--aria2 <path>`, or set `ARIA2C`.

## GitHub repos: clone vs zip

Same repo (ComfyUI, 1423 files), measured twice:

| Route | `git clone --depth 1` | zip + `tar -xf` |
|---|---|---|
| Direct | 4.6 s | 3.3 s + 1.4 s = 4.7 s |
| Via a mirror | 126.1 s | 29.6 s + 1.4 s = 31 s |

- Only need files → zip from `codeload.github.com` + `tar -xf` (never PowerShell `Expand-Archive`).
- Need history/branches/submodules/LFS/push → `git clone --depth 1` (direct, not through a mirror).
- Never plain full clone for reading code. GitHub archive zips have no Range support, so aria2 `-x16`
  cannot accelerate them.
- If direct download is slow, a mirror can be used instead; it is much faster for zip/release files
  than for `git clone`.

## Layout

Follows the Agent Skills open standard (a folder with `SKILL.md` + optional `scripts/`, `references/`,
`assets/`):

```
agentdl/
├── SKILL.md                      # the skill: YAML frontmatter (name, description) + English instructions
├── README.md                     # this file (English project docs)
├── README.zh-CN.md               # Chinese docs
├── LICENSE                       # Apache License 2.0
├── scripts/
│   └── fast_download.py          # probe → aria2c download (terminal progress) → checksum
└── references/
    ├── benchmarks.md             # measured numbers and flag rationale
    ├── troubleshooting.md        # error table and fixes
    └── install-aria2.md          # aria2c install (Windows/Linux/macOS)
```

How the skill works: `SKILL.md` is loaded when a download task comes up; `scripts/` and `references/`
are loaded only when needed.

## License / third-party

This project is released under the [Apache License 2.0](LICENSE).

Third-party: `aria2c` is not bundled here; install it separately (GPLv2+, keep its `COPYING` if redistributing).