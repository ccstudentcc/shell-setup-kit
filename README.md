# Shell Setup Kit

Reusable Bash environment setup for WSL2 Ubuntu with modular `~/.bashrc.d` scripts, `ble.sh`, Atuin, and `uv` config.

## What It Manages

### Packages
- `git`
- `curl`
- `ca-certificates`
- `jq`
- `unzip`
- `xz-utils`
- `ripgrep`
- `fd-find`
- `fzf`
- `bat`
- `tree`
- `build-essential`
- `pkg-config`
- `libssl-dev`
- `libffi-dev`
- `zlib1g-dev`
- `libsqlite3-dev`
- `python3-venv`
- `direnv`

### Tools
- `ble.sh`
- Atuin

### Copied Config Files
- `~/.bashrc.d/10-fzf.sh`
- `~/.bashrc.d/20-direnv.sh`
- `~/.bashrc.d/30-ble.sh.sh`
- `~/.bashrc.d/40-atuin.sh`
- `~/.config/shell-setup-kit/bashrc.append.sh`
- `~/.config/uv/uv.toml`

### Shell Edits
- a managed block in `~/.bashrc` that sources `~/.config/shell-setup-kit/bashrc.append.sh`

## What It Tracks
- `~/.local/state/shell-setup-kit/apt-packages.txt`
- `~/.local/state/shell-setup-kit/managed-paths.txt`
- `~/.local/state/shell-setup-kit/backup-map.tsv`
- `~/.local/state/shell-setup-kit/metadata.env`

These files let the uninstaller remove only repo-managed state and restore overwritten files when backups exist.

## Install

### Automated install
```bash
bash ./install.sh
```

### Options
```bash
bash ./install.sh --skip-packages
bash ./install.sh --skip-ble
bash ./install.sh --skip-atuin
bash ./install.sh --skip-atuin-import
bash ./install.sh --skip-configs
bash ./install.sh --no-apt-update
```

Legacy environment variables still work:
```bash
SKIP_PACKAGES=1 bash ./install.sh
SKIP_BLE=1 bash ./install.sh
SKIP_ATUIN=1 bash ./install.sh
SKIP_ATUIN_IMPORT=1 bash ./install.sh
SKIP_CONFIGS=1 bash ./install.sh
```

## Uninstall
```bash
bash ./uninstall.sh
```

### Keep selected parts
```bash
bash ./uninstall.sh --keep-packages
bash ./uninstall.sh --keep-ble
bash ./uninstall.sh --keep-atuin
bash ./uninstall.sh --keep-bashrc-d
bash ./uninstall.sh --keep-uv
bash ./uninstall.sh --keep-shell
```

Legacy uninstall environment variables still work:
```bash
SKIP_BASHRC_D=1 bash ./uninstall.sh
SKIP_BLE_REMOVE=1 bash ./uninstall.sh
SKIP_ATUIN_REMOVE=1 bash ./uninstall.sh
SKIP_UV_REMOVE=1 bash ./uninstall.sh
```

## Notes
- On Ubuntu, `bat` is provided as `batcat` and `fd-find` as `fdfind`.
- All shell fragments remain interactive-shell safe.
- `bashrc.append.sh` keeps the `bat` and `fd` aliases and sources `~/.bashrc.d`.
- Atuin bindings remain:
  `Ctrl+R` -> `atuin-search`
  `Up` arrow -> `atuin-up-search`

## Agent Notes
- Read [AGENTS.md](AGENTS.md) before editing scripts or shell fragments.
- Use repo-local `tmp/` for smoke tests or temporary installer work.
- If you change install or uninstall behavior, update this README and `AGENTS.md` in the same change.

## Validation
- `bash -n install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`
- `shellcheck install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`
- `shfmt -w -i 2 -ci install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`
- `test_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; mkdir -p "$test_home"; SKIP_PACKAGES=1 SKIP_BLE=1 SKIP_ATUIN=1 HOME="$test_home" bash ./install.sh`
- `test_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; HOME="$test_home" bash ./uninstall.sh --keep-packages`

## Troubleshooting
- `sudo: a terminal is required to read the password`
  Run the installer in an interactive terminal, or install packages manually first.
- `bat` or `fd` command not found
  On Ubuntu, the commands are `batcat` and `fdfind`. The managed snippet adds aliases.
- `ble.sh` not loading
  Ensure `~/.local/share/blesh/ble.sh` exists and restart the shell.
- Atuin not found after install
  Restart the shell or run `source ~/.bashrc`.

## License

[MIT](LICENSE)
