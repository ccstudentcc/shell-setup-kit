# Architecture

## Current State

`shell-setup-kit` currently centers on Bash-oriented installer scripts:

- `install.sh` installs packages and tools, copies managed files, and edits `~/.bashrc`
- `uninstall.sh` removes only repo-managed state and restores backups when possible
- `bashrc.append.sh` plus `bashrc.d/` provide interactive Bash fragments
- local machine state lives under `~/.local/state/shell-setup-kit/`

This structure is reliable for a Bash-first WSL setup. The redesign now adds a Python planning layer, manifest-backed profile loading, repo-owned `config/` assets for Bash and Zsh, and review directories for `init` and `sync pull`, but push/apply/copy flows are still incomplete outside managed entry-file blocks.

## Target State

The next architecture keeps execution close to the shell while moving structured reasoning into Python.

### Planning Layer

Python modules under `src/shell_setup_kit/` will own:

- manifest parsing
- profile and capability composition
- host detection
- entry-file scanning
- plan generation
- review artifact generation

### Execution Layer

Shell entrypoints under `scripts/` and existing install helpers will own:

- applying approved plans
- writing managed entry-file blocks
- copying managed fragments
- installing declared tools, plugins, and themes
- recording backups and rollback metadata

## Configuration Model

The repo will separate declarative inputs from deployed shell code:

- `manifests/` for profiles, capabilities, shells, plugins, and themes
- `config/shared/` for common shell logic
- `config/bash/` for Bash-specific fragments
- `config/zsh/` for Zsh-specific fragments and theme assets
- `runtime/templates/` for managed entry-file block templates

The first concrete assets now live in:

- `config/shared/env.sh`
- `config/shared/aliases.sh`
- `config/shared/functions.sh`
- `config/bash/interactive.sh`
- `config/zsh/interactive.zsh`

## Ownership Boundaries

- The repo is the source of truth for shared config, shell-specific config, and plugin or theme declarations.
- Secrets and environment-specific differences stay in local-only files outside the repo.
- Entry files such as `~/.bashrc` and `~/.zshrc` remain partially user-owned; the tool only manages explicit marked blocks.
- Reverse sync from the machine never mutates repo-owned files directly. It produces review artifacts first.
- Review artifacts for migration and reverse-sync flows should live under `tmp/reviews/<timestamp>-<action>/` so planning output stays separate from local machine state.
- Review directories should also include machine-readable metadata such as `review-metadata.json` so later commands can consume reviewed output without guessing file names.
- Init review directories should also include a machine-readable preview manifest so later flows can distinguish candidate snippets, previewed entry files, and diff artifacts without reparsing markdown.
- Init review directories may carry per-shell plan objects ahead of direct apply support so later flows can consume explicit shell targets and managed sources without rebuilding them from diffs.

## Primary Flows

### `setup init`

Scan existing machine config, classify known segments, write review artifacts, and apply only after confirmation.

### `setup sync push`

Resolve the active profile and capability set, then push repo-managed desired state to the current machine without rewriting entire entry files.

### `setup sync pull`

Collect candidate changes from known machine regions, classify them onto real repo-owned `config/` targets, and materialize additive diffs plus candidate snippet files for review.

### `setup sync review`

Turn pull results into explicit decisions. The current implementation writes a summary plus a `decision-template.json`, then supports a gated apply step that can `accept` (merge), `replace`, or `remove` candidate segments in repo-owned `config/` assets.
When a candidate conflicts with an existing alias or function definition, the status becomes `conflict`; these entries require `replace`, `remove`, `reject`, or `defer` instead of `accept`.
Conflict entries now include `conflict_details` with candidate and existing snippets plus line ranges, so review decisions can use concrete context without reopening the patch manually.

### `setup apply`

Apply a previously reviewed plan or candidate patch, write managed blocks or files, and record the resulting state for later rollback.

### `setup status`

Show the active profile, enabled capabilities, drift in managed files, and the state of declared tools, plugins, and themes.

### `setup rollback`

Restore the last applied managed state using tool-owned backups and state metadata.
