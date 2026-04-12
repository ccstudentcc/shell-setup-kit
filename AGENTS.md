# Repo Guidelines

## Scope
- `install.sh` is the main installer for packages, `ble.sh`, Atuin, managed config copies, and the marked `~/.bashrc` block.
- `uninstall.sh` removes only repo-managed state, restores backups when possible, and can keep selected parts.
- `bashrc.append.sh` is copied into `~/.config/shell-setup-kit/` and sourced from a marked block in `~/.bashrc`; keep it interactive-shell safe.
- `bashrc.d/` contains modular shell fragments copied into `~/.bashrc.d/`.
- `uv/uv.toml` holds the reusable `uv` config copied into `~/.config/uv/uv.toml`.

## Working Notes
- Read `README.md` first for expected install flow and user-facing behavior.
- Keep installer changes idempotent; rerunning `install.sh` should not duplicate shell blocks or managed copies.
- Preserve the current split between package install, tool install, config copy, and rollback metadata.
- This repo uses `tmp/` under the repo root during install for temporary `ble.sh` checkout work.
- When you change managed file paths or tool install behavior, update uninstall logic and README examples in the same patch.

## Validation
- Run `bash -n install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- Run `shellcheck install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- After shell edits, run `shfmt -w -i 2 -ci install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- If installer behavior changes, smoke-test with:
  `tmp_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; mkdir -p "$tmp_home"; SKIP_PACKAGES=1 SKIP_BLE=1 SKIP_ATUIN=1 HOME="$tmp_home" bash ./install.sh && HOME="$tmp_home" bash ./uninstall.sh --keep-packages`
