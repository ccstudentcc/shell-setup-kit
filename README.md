# Shell Setup Kit

Reusable Bash configuration with modular `~/.bashrc.d` scripts, `ble.sh` autosuggestions, Atuin history search, and `uv` mirror config.

## Contents
- `install.sh`: automated installer for packages, tools, and configs.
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
### 1) Automated install
```
./install.sh
```

### 2) Manual install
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

### 3) Configure uv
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
