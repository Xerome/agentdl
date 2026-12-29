# agentdl 中文说明

给 AI agent 用的「命令行下载加速」skill：用 aria2c 多连接分段下载大文件和 GitHub 仓库，
终端实时显示进度，支持断点续传与校验和，并给出实测过的「GitHub 仓库该 clone 还是下 zip」规则。

英文文档见 [README.md](README.md)，skill 本体见 [SKILL.md](SKILL.md)。

## 快速安装

环境要求：Python 3.9+ 和 `aria2c`（[安装 aria2c](references/install-aria2.md)）。

**方式 A —— git clone（推荐）**

```bash
git clone https://github.com/Xerome/agentdl.git <你的skills目录>/agentdl
```

**方式 B —— ZIP**

下载仓库 ZIP，解压后把文件夹放到 `<你的skills目录>/agentdl`（文件夹根目录必须有 `SKILL.md`）。

`<你的skills目录>` 是 agent 存放 skill 的目录（例如 `~/.claude/skills`）。刷新或重启 agent 后，
确认 skill 列表里出现 `agentdl`。

## 把安装指令发给 AI 助手

直接复制下面这段提示词发给你的 AI 助手：

```
请把 https://github.com/Xerome/agentdl 里的 agentdl skill 安装到你的 skills 目录：

1. 把仓库放到 <你的skills目录>/agentdl（如果 git 下载慢，就下载 ZIP 解压到那里）。
   确保 <你的skills目录>/agentdl/SKILL.md 位于文件夹根目录。
2. 确保 aria2c 已安装且在 PATH 中：Windows 执行 winget install -e --id aria2.aria2，
   macOS 执行 brew install aria2，Debian/Ubuntu 执行 sudo apt install aria2。
3. 确认 agentdl 这个 skill 已加载；之后我让你下载大文件或 GitHub 仓库时就用它。
```

## 为什么需要它

从网上下载文件时，单连接 `curl` 速度很慢，常只有几百 KB/s；`aria2c` 用 HTTP Range 把文件切成
多段并发下载。本机实测：

- jadx 发布包，110.8 MB：curl 233 KB/s → aria2 16 连接 **27.2 秒（4.07 MB/s）**，约 17 倍
- CUDA 13.5.0 Windows 安装包，2.65 GB：**101.2 秒（26.9 MB/s）**，MD5 与 NVIDIA 官方一致

## 快速开始

```bash
# 1. 先探测：文件大小、是否支持 Range（多线程的前提）
python scripts/fast_download.py --dry-run https://example.com/file.zip

# 2. 16 连接下载，aria2c 在终端每秒刷新进度（百分比、速度、连接数、ETA）
python scripts/fast_download.py https://example.com/file.zip -o D:/downloads

# 3. 带官方校验值下载（sha256 或 md5）
python scripts/fast_download.py https://example.com/file.exe -o D:/downloads --checksum sha256=<hex>
```

**如果直连速度慢，可以走镜像**：在文件 URL 前面加上可信镜像站的前缀后重试。
脚本需要 `aria2c` 在 `PATH` 中，或用 `--aria2 <路径>` 指定，或设置 `ARIA2C` 环境变量。

## GitHub 仓库：clone 还是 zip

同一个仓库（ComfyUI，1423 个文件）实测：

| 线路 | `git clone --depth 1` | zip + `tar -xf` |
|---|---|---|
| 直连 GitHub | 4.6 秒 | 3.3 秒 + 1.4 秒 = 4.7 秒 |
| 走镜像 | 126.1 秒 | 29.6 秒 + 1.4 秒 = 31 秒 |

规则：

- **只要源码文件**：下 zip 并用 `tar -xf` 解压。直连地址
  `https://codeload.github.com/<owner>/<repo>/zip/refs/heads/<branch>`；
  直连慢就在前面加可信镜像前缀。
- **需要历史、分支、submodule、Git LFS 或要提交代码**：直连 `git clone --depth 1`，
  不要走镜像（git 协议经镜像非常慢，126 秒 vs 4.6 秒）。
- **只是为了读代码，永远不要完整 `git clone`**（会拉完整历史）。
- **解压用 `tar -xf`**（Windows 10+、macOS、Linux 自带），不要用 PowerShell 的
  `Expand-Archive`（同一个 zip：11.4 秒 vs 1.4 秒）。
- GitHub 的 zip 是流式生成，没有 `Accept-Ranges`，`aria2 -x16` 对它无效。
- 直连 `github.com:443` 偶发连不上时先重试；镜像往往能作为替代。

## 目录结构

```
agentdl/
├── SKILL.md                      # skill 本体（英文）
├── README.md                     # 英文说明文档
├── README.zh-CN.md               # 中文说明（本文件）
├── LICENSE                       # Apache License 2.0
├── scripts/
│   └── fast_download.py          # 探测 → aria2c 下载（终端进度）→ 校验
└── references/
    ├── benchmarks.md             # 实测数据与参数依据（英文）
    ├── benchmarks.zh-CN.md       # 实测数据与参数依据（中文）
    ├── troubleshooting.md        # 报错对照表与处理办法（英文）
    ├── troubleshooting.zh-CN.md  # 报错对照表与处理办法（中文）
    ├── install-aria2.md          # aria2c 安装（英文）
    └── install-aria2.zh-CN.md    # aria2c 安装（中文）
```

**reference 中文版直达**：[benchmarks.zh-CN.md](references/benchmarks.zh-CN.md)、
[troubleshooting.zh-CN.md](references/troubleshooting.zh-CN.md)、
[install-aria2.zh-CN.md](references/install-aria2.zh-CN.md)

## 第三方说明

本项目采用 [Apache License 2.0](LICENSE)。

第三方：本仓库不打包 `aria2c`，需单独安装（GPLv2+；若再分发其目录请保留 `COPYING`）。