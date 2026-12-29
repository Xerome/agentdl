# Install aria2c

`fast_download.py` needs an `aria2c` executable. It looks in this order:

1. `--aria2 <path>` argument
2. `ARIA2C` environment variable
3. `aria2c` on `PATH`

## Install

```bash
winget install -e --id aria2.aria2    # Windows 10 1809+ / 11
scoop install aria2                   # Windows (Scoop)
choco install aria2                   # Windows (Chocolatey, admin terminal)
sudo apt install aria2                # Debian / Ubuntu
sudo dnf install aria2                # Fedora
brew install aria2                    # macOS
aria2c --version
```

Pick the line for your system, then open a new terminal and run `aria2c --version`.

## Notes

- aria2c runs as a command-line tool and does not stay in the background.
- aria2c is GPLv2+; keep its `COPYING` file if you redistribute it.