# 安装 aria2c

`fast_download.py` 需要一个可用的 `aria2c` 可执行文件，查找顺序如下：

1. `--aria2 <路径>` 参数
2. `ARIA2C` 环境变量
3. `PATH` 里的 `aria2c`

## 安装

```bash
winget install -e --id aria2.aria2    # Windows 10 1809+ / 11
scoop install aria2                   # Windows（Scoop）
choco install aria2                   # Windows（Chocolatey，管理员终端）
sudo apt install aria2                # Debian / Ubuntu
sudo dnf install aria2                # Fedora
brew install aria2                    # macOS
aria2c --version
```

按自己的系统选一行执行，然后新开一个终端运行 `aria2c --version` 验证。

## 说明

- aria2c 只作为命令行工具运行，不会驻留后台。
- aria2c 使用 GPLv2+ 许可；若再分发它，请保留其 `COPYING` 文件。