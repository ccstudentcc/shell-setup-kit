# Shell Setup Kit Design

## Context

`shell-setup-kit` currently manages a Bash-first WSL setup through `install.sh`, `uninstall.sh`, copied shell fragments, and managed state under `~/.local/state/shell-setup-kit/`. The next iteration should support both Bash and Zsh on multiple Linux/WSL machines used by the same person, without turning the repo into a generic public dotfiles framework.

The main design problem is not file copying. It is how to make configuration initialization, managed sync, partial migration, and conflict review predictable when home-directory entry files already contain years of hand-written shell logic.

## Goal

Turn `shell-setup-kit` into a hybrid shell setup tool that:

- keeps the repo as the source of truth for shared config, shell-specific config, and plugin or theme declarations
- supports both Bash and Zsh
- supports lightweight profile and capability composition for multiple Linux or WSL hosts
- keeps home-directory entry files only partially managed
- separates planning from execution so high-risk changes can be reviewed before apply

## Non-Goals

- do not build a general-purpose dotfiles product for arbitrary users
- do not add Windows write support or Windows-native setup flows
- do not introduce a Zsh plugin manager abstraction layer
- do not rewrite entire `~/.bashrc` or `~/.zshrc`
- do not attempt generic parsing of arbitrary shell code in the first implementation

## Design Constraints

- The repo is used primarily from WSL2 Ubuntu 24.04.
- Only secrets and environment-specific differences stay outside the repo by default.
- Common config should be pushed from the repo to the machine.
- Reverse sync from the machine must produce review artifacts first; it must not silently overwrite repo files.
- Conflicts never auto-resolve in favor of either side. The tool should surface diffs and ask for an explicit choice.
- The implementation should stay close to the existing repo shape: shell still performs installation and file writes, while Python handles structured planning and review generation.

## High-Level Approach

The tool should split into two layers.

### Planning Layer

A Python package reads manifests, detects the current host, scans entry files, compares desired and actual state, and emits plans plus review artifacts. This layer owns:

- manifest parsing
- profile and capability composition
- host detection
- migration scanning
- sync planning
- conflict and candidate diff generation

### Execution Layer

Thin shell entrypoints apply approved plans, copy managed fragments, write managed entry-file blocks, install dependencies, and manage backups and state files. This layer owns:

- file writes
- shell-specific installation commands
- plugin or theme checkout and update
- backup and rollback primitives
- smoke-test friendly execution in isolated `HOME` directories

## Command Model

The command surface should stay small and map directly to user intent.

### `setup init`

Initial migration entrypoint for a machine that already has shell config. It should:

1. scan existing Bash and Zsh entry files plus known managed paths
2. classify segments into shared config, shell-specific config, local-only config, and external resources
3. produce a migration plan and review artifacts
4. apply only after confirmation

### `setup sync push`

Push repo-managed desired state to the current machine. It should update normal managed files directly, but only touch managed blocks inside entry files.

### `setup sync pull`

Scan the current machine for candidate changes that could move back into the repo. It should not mutate repo files directly.

### `setup sync review`

Present or materialize conflict and candidate diffs so each segment can be resolved as:

- keep repo version
- accept machine version into a candidate repo patch
- keep machine-local and exclude from repo management

### `setup apply`

Apply a previously reviewed plan or candidate patch.

### `setup status`

Show the active profile, enabled capabilities, managed file drift, and declared plugin or theme state.

### `setup rollback`

Restore the previous version of tool-managed files and managed resources for the latest or requested apply plan.

## Repository Structure

The repo should evolve toward this layout:

```text
shell-setup-kit/
  manifests/
    shells/
      bash.toml
      zsh.toml
    plugins/
      bash.toml
      zsh.toml
    capabilities/
      shell-core.toml
      dev-cli.toml
      node.toml
    profiles/
      wsl-main.toml
      ubuntu-vm.toml
  config/
    shared/
      env.sh
      aliases.sh
      functions.sh
    bash/
      bashrc.d/
      interactive.sh
    zsh/
      zshrc.d/
      interactive.zsh
      p10k.zsh
  runtime/
    templates/
      bashrc.managed.sh
      zshrc.managed.sh
  scripts/
    setup
    apply-plan.sh
    install-plugin.sh
  src/shell_setup_kit/
    manifest.py
    profiles.py
    detect.py
    planner.py
    review.py
    apply.py
```

The repo can keep existing Bash installer assets during the transition, but the new planning and execution paths should move toward this structure instead of adding more Bash-only logic to `install.sh`.

## Data Model

`TOML` should be used for manifests because it is readable, structured, and stable enough for manual edits.

### Profiles

Profiles answer "what should this machine enable?" A profile should declare:

- enabled shells
- enabled capabilities
- host hints such as WSL or distro type

### Capabilities

Capabilities answer "what reusable bundle of behavior should be enabled?" A capability may declare:

- packages or tools
- shared fragments
- shell-specific fragments
- plugin or theme references

### Plugins and Themes

Plugin or theme manifests declare:

- source URL or installation source
- target path
- version policy
- shell scope
- role such as tool, plugin, or theme

The chosen version policy is mixed:

- core themes and critical items pin to a tag or commit
- lower-risk items may follow a branch

## Shell Layering

### Shared Layer

Shared fragments hold logic that is intentionally common across Bash and Zsh:

- shared environment exports that are not host-specific
- aliases such as `ll`, `la`, `l`, `bat`, and `fd`
- shared helper functions such as `code()`

### Bash Layer

Bash fragments hold Bash-specific behavior such as:

- `ble.sh`
- Bash completion
- Bash interactive enhancements
- `fnm env --shell bash`
- `atuin init bash`

### Zsh Layer

Zsh fragments hold Zsh-specific behavior such as:

- `compinit`
- Zsh completion and hooks
- `fnm env --shell zsh`
- `atuin init zsh`
- theme loading for `powerlevel10k`

### Theme Assets

Theme configuration such as `.p10k.zsh` should be treated as a managed asset that lives in the repo but remains a separate file when deployed to the machine.

## Entry File Strategy

Home entry files should remain partially user-owned.

### Bash

Keep in `~/.bashrc`:

- distro-provided startup skeleton
- core interactive checks
- history and prompt defaults that come from the distro skeleton

Move to repo-managed fragments:

- shared aliases and helper functions
- Bash fragment loading
- Bash tool hooks such as `ble.sh`, `atuin`, and `fnm`

### Zsh

Keep in `~/.zshrc`:

- only order-sensitive early bootstrap segments
- a local override hook if needed
- a single managed source block

Move to repo-managed fragments:

- Zsh tool hooks
- theme loading
- shared aliases and helper functions

### Managed Block Rule

The tool should only own explicit marked sections in entry files. It must not rewrite whole entry files.

## `init` Flow

`setup init` should run in four stages:

1. `scan`
   Read current entry files, known shell fragment directories, installed plugin or theme paths, and existing managed state.
2. `plan`
   Produce candidate repo fragments, manifest entries, entry-file diffs, and unresolved conflicts.
3. `review`
   Write review artifacts under a repo-local path such as `tmp/reviews/<timestamp>-init/`.
4. `apply`
   Backup touched files, write managed blocks, install declared dependencies, and record local state.

Review artifacts should include at minimum:

- a summary markdown file
- `bashrc` and `zshrc` diffs
- candidate shared, Bash, and Zsh fragments
- candidate manifest changes

## Sync Flow

### Push

`setup sync push` should:

- resolve the current profile and capabilities
- build the desired managed state
- update normal managed files directly
- update only managed blocks inside entry files
- warn if unmanaged entry-file regions drift in ways that may matter

### Pull

`setup sync pull` should:

- scan known collectible regions
- produce candidate patches and diffs
- avoid mutating repo-owned fragments directly

### Review

`setup sync review` should turn each collected segment into an explicit decision. No conflict should have an implicit winner.

## State and Rollback

Local machine state remains under `~/.local/state/shell-setup-kit/`. It should track:

- the applied profile and capability set
- managed paths
- backup mappings
- installed plugins or themes and their resolved versions
- the most recent applied plan identifier

Rollback should be scoped only to tool-managed changes. It should not claim to restore unrelated user edits outside managed files or managed entry-file blocks.

## MVP Scope

The first implementation should stay narrow.

### In Scope

- one primary profile such as `wsl-main`
- Bash and Zsh support
- shared plus shell-specific managed fragments
- shell-core capabilities with `fzf`, `direnv`, `atuin`, `ble.sh`, and `powerlevel10k`
- `init scan -> review -> apply`
- `sync push`
- `sync pull` that writes candidate review artifacts
- `status`
- `rollback`

### Out of Scope

- generic parsing of arbitrary shell code
- plugin manager abstraction
- Windows-native setup logic
- public multi-user packaging
- rich TUI or GUI review tooling

## Acceptance Criteria

This design is satisfied when the repo can evolve to a point where:

- the desired shell setup is declared through repo-managed fragments plus manifests
- Bash and Zsh machines can share common config while preserving shell-specific behavior
- entry files remain only partially managed
- initialization produces review artifacts before high-risk changes
- push and pull sync paths are distinct and auditable
- rollback is limited to tool-managed changes and documented as such
