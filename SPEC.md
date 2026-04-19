# SPEC

## Goal

Turn `shell-setup-kit` from a Bash-only installer into a hybrid Bash and Zsh setup tool for the user's Linux and WSL machines.

The repo should become the source of truth for:

- shared shell config
- shell-specific config
- plugin and theme declarations
- lightweight host profiles and reusable capabilities

The tool should support:

- reviewable initialization of existing home-directory shell configs
- repo-to-machine sync
- machine-to-repo candidate collection
- explicit conflict review
- reversible apply and rollback for tool-managed changes

## Non-Goals

- do not optimize for arbitrary third-party users
- do not add Windows-native setup or write flows
- do not introduce a plugin manager abstraction layer
- do not rewrite complete entry files such as `~/.bashrc` or `~/.zshrc`
- do not implement generic shell parsing in the first iteration

## Environment

- WSL2 Ubuntu 24.04 is the primary target
- Bash and Zsh are both in scope
- Linux paths and WSL-native tools are the baseline
- repo-local `tmp/` is used for review artifacts and smoke tests

## Constraints

- Only secrets and environment-specific differences stay out of the repo by default.
- Shared config and declarations are pushed from the repo to the machine.
- Reverse sync from the machine must generate review artifacts before it can affect repo-owned files.
- Conflict handling never chooses a winner automatically.
- The implementation should stay close to the current repo shape by using Python for planning and shell for execution.

## Acceptance

- A formal design doc exists at `docs/superpowers/specs/2026-04-19-shell-setup-kit-design.md`.
- A detailed implementation plan exists at `docs/superpowers/plans/2026-04-19-shell-setup-kit-restructure.md`.
- The repo architecture and operator docs reflect the Bash + Zsh, profile + capability direction.
- The implementation target includes `init`, `sync push`, `sync pull`, `sync review`, `apply`, `status`, and `rollback`.
- The implementation target includes manifest-backed profile and capability loading for at least one primary profile.
- Entry files remain partially user-owned and only explicit managed blocks are tool-owned.
- High-risk initialization and reverse-sync operations require review artifacts before apply.
- Push, pull, review, apply, and rollback behavior are each covered by code-level checks or isolated-home smoke tests before the redesign can be considered complete.
- Bash and Zsh flows both have end-to-end validation coverage in isolated-home smoke tests.
- Rollback scope is documented as limited to tool-managed changes and verified against saved backups.
