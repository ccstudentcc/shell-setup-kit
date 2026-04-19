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

## Design Docs
- Design baseline: [docs/superpowers/specs/2026-04-19-shell-setup-kit-design.md](docs/superpowers/specs/2026-04-19-shell-setup-kit-design.md)
- Implementation plan: [docs/superpowers/plans/2026-04-19-shell-setup-kit-restructure.md](docs/superpowers/plans/2026-04-19-shell-setup-kit-restructure.md)
- Architecture overview: [ARCHITECTURE.md](ARCHITECTURE.md)

## Redesign Assets
- `config/shared/`
  Shared shell assets that the redesign uses as repo-owned targets for common environment, alias, and function fragments.
- `config/bash/`
  Bash-specific interactive assets such as `fzf`, `direnv`, `ble.sh`, and `atuin` hooks.
- `config/zsh/`
  Zsh-specific interactive assets such as `compinit`, `fzf`, `direnv`, `atuin`, and `p10k` hooks.

## Experimental Redesign CLI
- `bash ./scripts/setup status`
  Resolve the current `wsl-main` profile and print the read-only shell bundle summary.
- `bash ./scripts/setup init --profile wsl-main --bashrc-path <tmp bashrc> --zshrc-path <tmp zshrc> --review-dir <tmp review>`
  Scan existing Bash and Zsh entry files, then write an init review directory with candidate fragments, entry-file diffs, previewed entry files, `review-metadata.json`, `init-preview.json`, and per-shell managed-block plan files.
- `bash ./scripts/setup sync push --profile wsl-main --shell bash --target-path <tmp target> --backup-root <tmp backup> --plan-out <tmp plan>`
  Generate a serialized managed-block plan without touching your real shell files.
- `bash ./scripts/setup sync push --profile wsl-main --shell zsh --target-path <tmp target> --backup-root <tmp backup> --review-dir <tmp review>`
  Generate a minimal review directory with `summary.md`, `review-metadata.json`, and `managed-block-plan.json`.
- `bash ./scripts/setup sync pull --profile wsl-main --bashrc-path <tmp bashrc> --zshrc-path <tmp zshrc> --review-dir <tmp review>`
  Scan known collectible regions from the current shell entry files and write a review directory with candidate fragments plus additive diffs against the real repo-owned `config/` assets. This command does not modify repo-owned files.
- `bash ./scripts/setup sync review --review-dir <tmp review>`
  Read a `sync pull` review directory and write `sync-review-summary.md` plus `decision-template.json` so each candidate stays explicit and reviewable. Conflict entries include `conflict_details` with candidate and existing snippets plus line ranges. Candidate line ranges are relative to generated candidate files, and existing line ranges are relative to repo target files under `config/`.
- `bash ./scripts/setup sync review --review-dir <tmp review> --apply-approved`
  Apply approved decisions from `decision-template.json` back into repo-owned `config/` assets. `pending-review` and `conflict` entries both require explicit decisions (`accept`, `replace`, `remove`, `reject`, or `defer`) before apply, and `conflict` entries must not use `accept`.
- `bash ./scripts/setup apply --plan <tmp plan>`
  Apply a generated managed-block plan to the chosen target path and create a backup.
- `bash ./scripts/setup apply --review-dir <tmp review>`
  Apply a `sync push` review directory by reading `review-metadata.json` to locate the generated plan file.
- `bash ./scripts/setup apply --review-dir <tmp init-review> --shell bash`
  Apply the Bash or Zsh plan from an `init` review directory. `--shell` is required so the tool never guesses which entry file to touch.

These redesign commands are still experimental. Keep them pointed at repo-local `tmp/` paths until the real review, rollback, and conflict-resolution flows are complete.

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
