# Shell Setup Kit

Reusable Bash configuration with modular `~/.bashrc.d` scripts, `ble.sh` autosuggestions, Atuin history search, and `uv` mirror config.

## Contents
- `bashrc.append.sh`: safe, interactive-only snippet to source `~/.bashrc.d` and add aliases.
- `bashrc.d/`: modular enhancements (fzf, direnv, ble.sh, atuin).
- `uv/uv.toml`: `uv` index mirror config (Tsinghua PyPI).

## Prerequisites
Suggested packages (Ubuntu):
```
sudo apt-get update
sudo apt-get install -y \
  git curl ca-certificates jq unzip xz-utils ripgrep fd-find fzf bat tree \
  build-essential pkg-config libssl-dev libffi-dev zlib1g-dev libsqlite3-dev \
  python3-venv direnv
```
Notes:
- `bat` command is `batcat` on Ubuntu.
- `fd-find` command is `fdfind` on Ubuntu.

## Install
### 1) Bash config
Create `~/.bashrc.d` if it does not exist:
```
mkdir -p ~/.bashrc.d
```
Copy the scripts:
```
cp -r bashrc.d/* ~/.bashrc.d/
```
Append the snippet (interactive-only safe):
```
cat bashrc.append.sh >> ~/.bashrc
```
Reload:
```
source ~/.bashrc
```

### 2) Install ble.sh
```
mkdir -p ~/tmp
rm -rf ~/tmp/ble.sh

git clone --recursive --depth 1 --shallow-submodules \
  https://github.com/akinomyoga/ble.sh ~/tmp/ble.sh

make -C ~/tmp/ble.sh install PREFIX=~/.local
```

### 3) Install Atuin
```
curl --proto '=https' --tlsv1.2 -LsSf https://setup.atuin.sh | sh -s -- --non-interactive
```
Import history (optional but recommended):
```
~/.atuin/bin/atuin import auto
```

### 4) Configure uv
```
mkdir -p ~/.config/uv
cp uv/uv.toml ~/.config/uv/uv.toml
```

## Notes
- All scripts are guarded to run only in interactive shells.
- Atuin bindings:
  - `Ctrl+R` -> `atuin-search`
  - `Up` arrow -> `atuin-up-search`

## License
No license specified.
