# IMPLEMENTATION PLAN

## Current Focus

Align the repo around the approved Bash + Zsh redesign before touching implementation code.

Reference documents:

- `docs/superpowers/specs/2026-04-19-shell-setup-kit-design.md`
- `docs/superpowers/plans/2026-04-19-shell-setup-kit-restructure.md`

## Stages

1. Documentation baseline
   Write the design doc, architecture doc, implementation plan, and task-tracking updates so the repo describes the new target truth.
2. Planning kernel scaffold
   Add a Python CLI and core modules for manifests, profiles, host detection, planning, review generation, and apply orchestration.
3. Declarative config split
   Introduce `shell-core` manifests plus `config/shared`, `config/bash`, and `config/zsh` assets without breaking existing Bash behavior during the transition.
4. Safe apply and status
   Implement managed block rendering, state tracking, push planning, status reporting, and rollback primitives.
5. Reviewable migration flow
   Implement `init scan -> review -> apply` for current Bash and Zsh patterns.
6. Reverse-sync flow
   Implement `sync pull` plus `sync review` so machine changes become candidate patches instead of silent repo edits.
7. End-to-end validation
   Run unit tests, shell validation, and isolated-home smoke tests for the supported flows.

## Workflow Baseline

- Treat each stage as a gate: design or plan updates first, implementation second, validation third, then an `$agents-md-improver` pass before handoff.
- Keep the first implementation frozen to `wsl-main` plus `shell-core`; route optional capabilities such as `dev-cli` into later stages instead of expanding the MVP in flight.
- Materialize reviewable outputs for migration and reverse-sync work under `tmp/reviews/<timestamp>-<action>/`.
- Keep per-phase decisions, deferred ideas, and blockers in `TASK_STATUS.md`; keep only durable agent rules in `AGENTS.md`.

## Command Validation Matrix

- `setup init`
  Verify that review artifacts appear under `tmp/reviews/`, and that no entry file is modified before confirmation.
- `setup sync push`
  Verify that only managed files or managed blocks change, and that unmanaged regions remain untouched.
- `setup sync pull`
  Verify that candidate patches or diffs are produced without mutating repo-owned fragments.
- `setup sync review`
  Verify that each candidate change can be resolved explicitly instead of auto-choosing a winner.
- `setup apply`
  Verify that approved plans write managed state and backup metadata together.
- `setup status`
  Verify that the active profile, enabled capabilities, and managed drift are visible from one command.
- `setup rollback`
  Verify that the last approved apply can restore tool-managed files from saved backups.

## Validation Strategy

- Keep the first implementation narrow to one main profile such as `wsl-main`.
- Keep the first implementation narrow to one core capability such as `shell-core`; defer optional capabilities like `dev-cli` until the core Bash and Zsh flow is verified.
- Add focused tests around manifest loading, plan generation, managed block writes, scan detection, and rollback.
- Reuse isolated `HOME` smoke tests under `tmp/` for apply-path verification.
- Ensure isolated-home smoke tests cover both Bash and Zsh paths instead of only the Bash wrapper.
- Continue to run `bash -n`, `shellcheck`, and `shfmt` for shell entrypoints and helper scripts.

## Sequencing Risks

- The current repo already has working Bash install and uninstall flows, so migration work should preserve them until the new command surface is ready.
- Entry-file migration is risky because `~/.bashrc` and `~/.zshrc` contain user-owned historical content; the first iteration should only recognize known patterns.
- Reverse sync can become unsafe if it writes repo files directly; review artifacts must remain the gate.

## Current Status

- Design direction has been approved in discussion.
- Formal design and plan docs have been written before code changes.
- A reviewer pass has been completed and its document findings have been folded back into the docs.
- A development workflow baseline now exists for phase gates, MVP freeze, review artifact paths, and command-level validation.
- The current implementation slice now includes a uv-managed Python CLI scaffold, manifest loading, host detection, local applied-state helpers, plan serialization, template rendering, safe managed-block replacement primitives, a generated `sync push -> apply` path for managed-block plans, machine-readable review metadata, an `init` scan/review flow whose review directory can now be applied through `apply --review-dir --shell <bash|zsh>`, a real `config/` asset layer, a `sync pull` path that diffs machine candidates against those repo-owned assets, and a `sync review` flow that can apply approved `accept`/`replace`/`remove` decisions back into `config/` assets with structured conflict details (snippets plus line ranges).
