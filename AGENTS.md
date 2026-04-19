# Repo Guidelines

## Scope
- `install.sh` is the main installer for packages, `ble.sh`, Atuin, managed config copies, and the marked `~/.bashrc` block.
- `uninstall.sh` removes only repo-managed state, restores backups when possible, and can keep selected parts.
- `scripts/setup` is the thin shell entrypoint for the redesign CLI; keep orchestration logic in Python under `src/shell_setup_kit/`.
- `manifests/` holds the declarative profile, capability, and shell inputs for the redesign.
- `config/` holds the repo-owned shell assets for the redesign target state and reverse-sync diff targets.
- `runtime/templates/` holds managed block templates for the redesign apply path.
- `tests/` covers the Python CLI and manifest loading for the redesign.
- `pyproject.toml` and `uv.lock` define the uv-managed Python environment for the redesign.
- `bashrc.append.sh` is copied into `~/.config/shell-setup-kit/` and sourced from a marked block in `~/.bashrc`; keep it interactive-shell safe.
- `bashrc.d/` contains modular shell fragments copied into `~/.bashrc.d/`.
- `uv/uv.toml` holds the reusable `uv` config copied into `~/.config/uv/uv.toml`.

## Working Notes
- Read `README.md` first for expected install flow and user-facing behavior.
- For the redesign workflow in this repo, complete work in phase order: design or plan updates, implementation, validation, then `$agents-md-improver` before handoff.
- At the end of each completed work phase in this repo, use `$agents-md-improver` to decide whether the phase exposed a durable repo-specific `AGENTS.md` update; keep one-off phase notes in task docs instead.
- Use `uv run` for Python commands in this repo instead of calling `python3` directly; keep `uv.lock` in sync when Python dependencies change.
- Keep installer changes idempotent; rerunning `install.sh` should not duplicate shell blocks or managed copies.
- Preserve the current split between package install, tool install, config copy, and rollback metadata.
- This repo uses `tmp/` under the repo root during install for temporary `ble.sh` checkout work.
- When you change managed file paths or tool install behavior, update uninstall logic and README examples in the same patch.
- Validate high-risk shell flows such as `init`, `sync push`, `sync pull`, and `rollback` with isolated `HOME` and `ZDOTDIR` paths under `tmp/` instead of the real home directory.

## Validation
- When you change `scripts/setup`, `src/shell_setup_kit/`, `manifests/`, `runtime/templates/`, or `config/`, run `uv run python -m unittest discover -s tests -v`.
- When you change `scripts/setup`, run `bash -n scripts/setup`.
- When you change `config/shared/` or `config/bash/`, run `bash -n config/shared/*.sh config/bash/*.sh`; when you change `config/zsh/`, run `zsh -n config/zsh/*.zsh`.
- Run `bash -n install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- Run `shellcheck install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- After shell edits, run `shfmt -w -i 2 -ci install.sh uninstall.sh bashrc.append.sh bashrc.d/*.sh`.
- If installer behavior changes, smoke-test with:
  `tmp_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; mkdir -p "$tmp_home"; SKIP_PACKAGES=1 SKIP_BLE=1 SKIP_ATUIN=1 HOME="$tmp_home" bash ./install.sh && HOME="$tmp_home" bash ./uninstall.sh --keep-packages`
