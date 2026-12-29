# 实测数据（2026-12-29，Windows，无代理环境变量）

环境：Windows、PowerShell、curl 8.21、aria2 1.37.0、git 2.56.1、Python 3.13。
所有数字均来自真实下载（标注「预计」的除外）。

## 1. 大体积发布包：jadx 110.8 MB zip

| 方式 | 耗时 | 平均速度 | 说明 |
|---|---|---|---|
| `curl` 单连接（前 12 秒采样） | 12 秒 → 2.87 MB | 233 KB/s | 按此推算完整 110.8 MB 约需 8.3 分钟 |
| `aria2c -x16 -s16 -k1M -c` | 27.2 秒 | 4.07 MB/s | 峰值 11.7 MB/s；比 curl 快约 17 倍 |

## 2. 大体积安装包：CUDA 13.5.0 Windows 安装程序，2.65 GB

URL：`https://developer.download.nvidia.com/compute/cuda/13.5.0/local_installers/cuda_13.5.0_windows_x86_64.exe`
MD5 期望值：`7EDD4D268E61571E06FE13ACB676CE0D`（来自 NVIDIA 的 `md5sum.txt`）

| 方式 | 耗时 | 平均速度 | 说明 |
|---|---|---|---|
| `aria2c -x16 -s16 -k1M -c --checksum=md5=<MD5>` | 101.2 秒 | 26.9 MB/s | 峰值 42-44 MB/s，16 连接，MD5 校验通过 |

## 3. GitHub 仓库：clone 与 zip 对比（ComfyUI，master，1423 个文件）

zip 地址（`/archive/refs/heads/master.zip` 实际跳转到 codeload 端点）：
`https://codeload.github.com/comfyanonymous/ComfyUI/zip/refs/heads/master` —— 13.4 MB，
没有 `Content-Length`，没有 `Accept-Ranges`（流式输出，aria2 无法分段）。

| 线路 | 方式 | 耗时 | 说明 |
|---|---|---|---|
| 直连 | `git clone --depth 1` | **4.6 秒** | 磁盘总计 64.4 MB，其中 `.git` 13.2 MB |
| 直连 | zip 下载（curl） | 3.3 秒 | 13.4 MB（4.37 MB/s） |
| 直连 | zip + `tar -xf` 解压 | **合计 4.7 秒** | 解压 1.4 秒 |
| 直连 | zip + PowerShell `Expand-Archive` 解压 | 合计 14.7 秒 | 解压 11.4 秒 —— 比 tar 慢 8 倍 |
| 走镜像 | zip 下载（curl） | **29.6 秒** | 解压再加 1.4 秒 → 约 31 秒 |
| 走镜像 | `git clone --depth 1` | **126.1 秒** | 包只有约 13 MB，但 git 经镜像的 smart-HTTP 握手非常慢 |
| 走镜像 | `git ls-remote`（仅握手） | 18.4 秒 | 直连为 2.0 秒 |

### 结论

1. **直连且网络正常时**：`git clone --depth 1` 与 zip + `tar -xf` 基本打平
   （4.6 秒 vs 4.7 秒）。差别只在 zip 多一步解压，用 `tar -xf` 只多花约 1.4 秒。
2. **走镜像时**：zip 快约 4 倍（29.6 秒 vs 126.1 秒）。镜像转发静态压缩包比转发 git 的
   smart-HTTP 协商与 pack 传输要快得多。
3. **只读场景永远不要用完整 `git clone`** —— 它会下载完整历史，体积和耗时都远大于 `--depth 1`。
4. **zip 的局限**：没有 `.git`（不能 `git pull`，没有历史和分支），不含 submodule，不含 Git LFS
   文件。需要这些时必须用 clone。
5. **不要对 GitHub 的 archive zip 尝试 `aria2 -x16`** —— 它不支持 Range，只会退化成单连接。
6. **解压**：`tar -xf file.zip -C dir` 是跨平台且最快的方式（Windows 10+ 自带 bsdtar）。
   避免使用 `Expand-Archive`。

## 4. 推荐的 aria2 参数（原因）

```
-x16 -s16 -k1M -c --file-allocation=none --auto-file-renaming=false
--max-tries=5 --retry-wait=2 --connect-timeout=15 --timeout=30 --summary-interval=1
```

- `-x16` / `-s16`：每台服务器 16 条并发连接（aria2 上限），4-27 MB/s 的成绩就来自这里。
- `-k1M`：分片粒度（默认，aria2 允许的最小值）。
- `-c`：续传未完成的文件；保留 `.aria2` 控制文件。
- `--file-allocation=none`：避免 Windows/NTFS 上缓慢的预分配。
- `--lowest-speed-limit`：**不要默认设置**；它按单条连接判定，会把较慢主机上健康的
  分段下载全部中断（在 python.org FTP 上实测：16 条连接每条都 < 50 KB/s）。
- `--checksum=sha-256=<HEX>`（或 `md5=<HEX>`）：下载完成后由 aria2 校验，不一致则返回非零退出码。
- `--summary-interval=1`：每秒向终端打印一行进度，用户可以直接看到速度。
