# 报错与排错对照表

| 现象 | 原因 | 处理办法 |
|---|---|---|
| `curl: (28) Failed to connect to github.com:443 after 21000 ms` | 某些网络下直连 `github.com` 不稳定（测试时失败过两次，而 `codeload.github.com` 正常） | 重试一次；仓库压缩包直接请求 `https://codeload.github.com/<owner>/<repo>/zip/refs/heads/<branch>`；若直连仍然很慢或连不上，在 URL 前加可信镜像前缀 |
| 镜像返回 `429 Too Many Requests` | 镜像限流 | 退避等待（睡 30-60 秒）后重试一次；或改走直连；不要在循环里反复请求镜像 |
| aria2 中断并报 `errorCode=5 Too slow Downloading speed: 29276 <= 51200(B/s)` | `--lowest-speed-limit` 是**按单条连接**判定的，16 条连接时健康下载也会丢失分片 | 不要开 `--lowest-speed-limit`（`fast_download.py` 默认 `0`）；确实要设卡死阈值就用 `--lowest-speed-limit 5K` |
| 服务器没有 `Accept-Ranges: bytes` | 文件是流式生成/动态输出（例如 GitHub codeload 的 zip） | 多线程没用，aria2 会退化为单连接。接受它，或换一个互联更好的镜像 |
| `aria2 exit code 32` | 校验和不匹配 | 重新下载；以官方来源公布的校验值为准，不要用镜像自己给的 |
| `aria2 exit code 28` | aria2 参数错误（例如 `--checksum=sha256=...`） | aria2 要求写成 `sha-256=<HEX>`；`fast_download.py` 会自动转换 `sha256=`、`sha1=`、`md5=` |
| 断点续传从 0 开始 | 没加 `-c`，或半成品 `.aria2` 控制文件被删了 | 始终保留 `-c` 和 `*.aria2` 文件直到下载完成 |
| 需要走本地代理 | 部分环境下 aria2 不读 `HTTP_PROXY` 环境变量 | 给 `fast_download.py` 传 `--proxy http://127.0.0.1:7890`（对应 `--all-proxy`） |

## 手动兜底命令（不用脚本）

```bash
aria2c -x16 -s16 -k1M -c --file-allocation=none --max-tries=5 --retry-wait=2 \
  --timeout=30 --summary-interval=1 --checksum=sha-256=<HEX> -d <dir> -o <file> <URL>
```

```bash
curl -L --retry 3 --retry-delay 3 -C - -o <file> <URL>     # 单连接兜底
```

GitHub 仓库：直连 `git clone --depth 1 <url>`，或下载 codeload zip 后用 `tar -xf` 解压；
实测取舍见 `benchmarks.zh-CN.md`。直连速度慢时，文件下载可以走镜像。
