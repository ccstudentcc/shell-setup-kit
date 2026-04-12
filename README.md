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

### Config options
You can skip parts of the installer via environment variables:
```
SKIP_PACKAGES=1 ./install.sh
SKIP_BLE=1 ./install.sh
SKIP_ATUIN=1 ./install.sh
SKIP_ATUIN_IMPORT=1 ./install.sh
SKIP_CONFIGS=1 ./install.sh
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

## Uninstall
```
./uninstall.sh
```
Optional flags:
```
SKIP_BASHRC_D=1 ./uninstall.sh
SKIP_BLE_REMOVE=1 ./uninstall.sh
SKIP_ATUIN_REMOVE=1 ./uninstall.sh
SKIP_UV_REMOVE=1 ./uninstall.sh
```
Note: `~/.bashrc` is not modified by the uninstaller. If you appended `bashrc.append.sh`, remove that snippet manually.

## Troubleshooting
- `sudo: a terminal is required to read the password`  
  Run the installer in an interactive terminal, or execute package install commands manually.
- `bat` or `fd` command not found  
  On Ubuntu, the commands are `batcat` and `fdfind`. The alias snippet in `bashrc.append.sh` maps them.
- `ble.sh` not loading  
  Ensure `~/.local/share/blesh/ble.sh` exists and restart the shell.
- Atuin not found after install  
  Run `source ~/.bashrc` or restart your shell so `~/.atuin/bin` is added to `PATH`.

## License
No license specified.
