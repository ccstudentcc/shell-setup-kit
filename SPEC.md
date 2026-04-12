# SPEC

## Goal
Turn `shell-setup-kit` into a more reusable Bash environment repo with:
- a clear license
- stronger repo guidance for agents and contributors
- install and uninstall scripts that track what they manage
- safer rollback behavior for copied config files and shell setup

## Environment
- WSL2 Ubuntu 24.04
- bash
- repo-local `tmp/` for temporary installer work and smoke tests

## Acceptance
- `install.sh` records apt packages it installed and files it manages
- `uninstall.sh` removes only repo-managed state and restores backups when available
- `README.md` documents agent workflow, validation, and rollback behavior
- `LICENSE` is present
- scripts pass `bash -n`, `shellcheck`, `shfmt`, and an isolated-home smoke test
