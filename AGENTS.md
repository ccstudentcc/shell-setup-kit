# Repo Guidelines

## Scope
- `install.sh` is the main installer for packages, `ble.sh`, Atuin, and local config copies.
- `uninstall.sh` removes copied shell fragments and selected installed assets, but does not edit `~/.bashrc`.
- `bashrc.append.sh` is the snippet users append to `~/.bashrc`; keep it interactive-shell safe.
- `bashrc.d/` contains modular shell fragments copied into `~/.bashrc.d/`.
- `uv/uv.toml` holds the reusable `uv` config copied into `~/.config/uv/uv.toml`.

## Working Notes
- Read `README.md` first for expected install flow and user-facing behavior.
- Keep installer changes idempotent; rerunning `install.sh` should not duplicate shell snippets or configs.
- Preserve the current split between package install, tool install, and config copy steps.
- This repo uses `tmp/` under the repo root during install for temporary `ble.sh` checkout work.

## Validation
- Run `bash -n install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- Run `shellcheck install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- After shell edits, run `shfmt -w -i 2 -ci install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- If installer behavior changes, smoke-test with:
  `tmp_home="$(mktemp -d)"; SKIP_PACKAGES=1 SKIP_BLE=1 SKIP_ATUIN=1 HOME="$tmp_home" bash ./install.sh && SKIP_BLE_REMOVE=1 SKIP_ATUIN_REMOVE=1 HOME="$tmp_home" bash ./uninstall.sh`
