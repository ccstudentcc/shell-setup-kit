# Shell Setup Kit Restructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the current Bash-only setup flow with a hybrid Bash and Zsh planning-plus-execution tool that supports profiles, capabilities, reviewable migration, and reversible managed sync.

**Architecture:** A Python planning layer reads manifests, scans current machine state, and emits reviewable plans. Thin shell entrypoints apply approved plans, manage backups, and install declared tools, plugins, and themes without rewriting entire entry files.

**Tech Stack:** Python 3, Bash, TOML manifests, shellcheck, shfmt, pytest or unittest, isolated `HOME` smoke tests under `tmp/`

---

### Task 1: Establish the New Documentation and Repo Skeleton

**Files:**
- Create: `docs/superpowers/specs/2026-04-19-shell-setup-kit-design.md`
- Create: `docs/superpowers/plans/2026-04-19-shell-setup-kit-restructure.md`
- Create: `ARCHITECTURE.md`
- Modify: `README.md`
- Modify: `SPEC.md`
- Modify: `IMPLEMENTATION_PLAN.md`
- Modify: `TASK_STATUS.md`

- [ ] **Step 1: Align repo docs with the approved design**

Write the design summary, architecture direction, and task-tracking documents so the repo no longer describes a Bash-only target.

- [ ] **Step 2: Review the docs for consistency**

Run: `git -C /home/chenpeng/coding/repo/shell-setup-kit status --short -- README.md ARCHITECTURE.md SPEC.md IMPLEMENTATION_PLAN.md TASK_STATUS.md docs/superpowers/specs/2026-04-19-shell-setup-kit-design.md docs/superpowers/plans/2026-04-19-shell-setup-kit-restructure.md`
Expected: all tracked and untracked doc files that belong to this change are visible

Run: `git -C /home/chenpeng/coding/repo/shell-setup-kit diff -- README.md ARCHITECTURE.md SPEC.md IMPLEMENTATION_PLAN.md TASK_STATUS.md docs/superpowers/specs/2026-04-19-shell-setup-kit-design.md docs/superpowers/plans/2026-04-19-shell-setup-kit-restructure.md`
Expected: tracked doc edits match the new design direction

### Task 2: Scaffold the New Command Surface

**Files:**
- Create: `scripts/setup`
- Create: `src/shell_setup_kit/__init__.py`
- Create: `src/shell_setup_kit/cli.py`
- Modify: `README.md`
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write the failing CLI smoke test**

Create a test that verifies `setup --help` exposes `init`, `sync`, `status`, `apply`, and `rollback`.

- [ ] **Step 2: Run the CLI test to confirm it fails**

Run: `python -m pytest tests/test_cli.py -q`
Expected: fail because the CLI entrypoint does not exist yet

- [ ] **Step 3: Add the minimal CLI scaffold**

Implement a Python CLI entrypoint plus a thin `scripts/setup` wrapper that dispatches to it.

- [ ] **Step 4: Re-run the CLI test**

Run: `python -m pytest tests/test_cli.py -q`
Expected: pass

### Task 3: Define Manifest and Profile Loading

**Files:**
- Create: `manifests/shells/bash.toml`
- Create: `manifests/shells/zsh.toml`
- Create: `manifests/capabilities/shell-core.toml`
- Create: `manifests/profiles/wsl-main.toml`
- Create: `src/shell_setup_kit/manifest.py`
- Create: `src/shell_setup_kit/profiles.py`
- Test: `tests/test_manifest.py`

- [ ] **Step 1: Write manifest parsing tests**

Cover valid manifest loading, missing required keys, and profile-to-capability resolution.

- [ ] **Step 2: Run manifest tests to verify failure**

Run: `python -m pytest tests/test_manifest.py -q`
Expected: fail because loaders and manifests are missing

- [ ] **Step 3: Add minimal manifest schema and loaders**

Implement manifest loading with enough validation to support one primary profile and one core capability.

- [ ] **Step 4: Re-run manifest tests**

Run: `python -m pytest tests/test_manifest.py -q`
Expected: pass

### Task 4: Add Local State and Host Detection

**Files:**
- Create: `src/shell_setup_kit/detect.py`
- Create: `src/shell_setup_kit/state.py`
- Test: `tests/test_detect.py`
- Test: `tests/test_state.py`

- [ ] **Step 1: Write detection and state tests**

Cover WSL detection, default state-directory resolution, and state record round-tripping.

- [ ] **Step 2: Run the tests to confirm failure**

Run: `python -m pytest tests/test_detect.py tests/test_state.py -q`
Expected: fail because detection and state modules do not exist

- [ ] **Step 3: Implement host detection and state helpers**

Support current-host detection plus reading and writing a minimal apply-state record.

- [ ] **Step 4: Re-run the tests**

Run: `python -m pytest tests/test_detect.py tests/test_state.py -q`
Expected: pass

### Task 5: Implement Managed Block Rendering and Safe Apply Primitives

**Files:**
- Create: `runtime/templates/bashrc.managed.sh`
- Create: `runtime/templates/zshrc.managed.sh`
- Create: `src/shell_setup_kit/apply.py`
- Create: `scripts/apply-plan.sh`
- Modify: `install.sh`
- Modify: `uninstall.sh`
- Test: `tests/test_apply.py`

- [ ] **Step 1: Write apply-layer tests**

Cover rendering managed blocks, writing backups, and replacing only marked entry-file sections.

- [ ] **Step 2: Run the apply tests to confirm failure**

Run: `python -m pytest tests/test_apply.py -q`
Expected: fail because apply primitives and templates do not exist

- [ ] **Step 3: Implement minimal safe apply behavior**

Add apply helpers that update only marked sections and record backup metadata for rollback.

- [ ] **Step 4: Re-run the apply tests**

Run: `python -m pytest tests/test_apply.py -q`
Expected: pass

- [ ] **Step 5: Run shell validation on modified scripts**

Run: `bash -n install.sh uninstall.sh scripts/apply-plan.sh`
Expected: no syntax errors

### Task 6: Implement `setup sync push` and `setup status`

**Files:**
- Create: `config/shared/env.sh`
- Create: `config/shared/aliases.sh`
- Create: `config/shared/functions.sh`
- Create: `config/bash/interactive.sh`
- Create: `config/zsh/interactive.zsh`
- Create: `src/shell_setup_kit/planner.py`
- Modify: `src/shell_setup_kit/cli.py`
- Test: `tests/test_push.py`
- Test: `tests/test_status.py`

- [ ] **Step 1: Write push and status tests**

Cover desired-state composition from one profile and one capability plus drift-free status output.

- [ ] **Step 2: Run the tests to confirm failure**

Run: `python -m pytest tests/test_push.py tests/test_status.py -q`
Expected: fail because the planner and config assets are missing

- [ ] **Step 3: Implement desired-state planning for push**

Generate managed file content and status summaries for the current profile.

- [ ] **Step 4: Re-run the tests**

Run: `python -m pytest tests/test_push.py tests/test_status.py -q`
Expected: pass

### Task 7: Implement `setup init scan -> review -> apply`

**Files:**
- Create: `src/shell_setup_kit/scan.py`
- Create: `src/shell_setup_kit/review.py`
- Modify: `src/shell_setup_kit/planner.py`
- Modify: `src/shell_setup_kit/cli.py`
- Test: `tests/test_init_scan.py`
- Test: `tests/test_review_artifacts.py`

- [ ] **Step 1: Write migration-scan tests**

Cover known-segment detection for current Bash and Zsh patterns such as shared aliases, `fnm`, `atuin`, `ble.sh`, and `powerlevel10k`.

- [ ] **Step 2: Run the tests to confirm failure**

Run: `python -m pytest tests/test_init_scan.py tests/test_review_artifacts.py -q`
Expected: fail because scan and review modules do not exist

- [ ] **Step 3: Implement the initial migration planner**

Produce review directories under `tmp/reviews/<timestamp>-init/` with summary markdown, entry-file diffs, and candidate fragment files.

- [ ] **Step 4: Re-run the tests**

Run: `python -m pytest tests/test_init_scan.py tests/test_review_artifacts.py -q`
Expected: pass

### Task 8: Implement `setup sync pull`, `sync review`, and `rollback`

**Files:**
- Modify: `src/shell_setup_kit/review.py`
- Modify: `src/shell_setup_kit/apply.py`
- Modify: `src/shell_setup_kit/cli.py`
- Modify: `uninstall.sh`
- Test: `tests/test_pull.py`
- Test: `tests/test_rollback.py`

- [ ] **Step 1: Write pull and rollback tests**

Cover candidate patch generation from collectible regions and file-level rollback from saved backups.

- [ ] **Step 2: Run the tests to confirm failure**

Run: `python -m pytest tests/test_pull.py tests/test_rollback.py -q`
Expected: fail because pull planning and rollback wiring are incomplete

- [ ] **Step 3: Implement the minimal pull, review, and rollback flow**

Generate candidate patches without mutating repo files, then support applying or rolling back the latest approved plan.

- [ ] **Step 4: Re-run the tests**

Run: `python -m pytest tests/test_pull.py tests/test_rollback.py -q`
Expected: pass

### Task 9: Run End-to-End Verification and Update Usage Docs

**Files:**
- Modify: `README.md`
- Modify: `AGENTS.md`
- Modify: `TASK_STATUS.md`
- Test: `tmp/test-home/`

- [ ] **Step 1: Run isolated-home smoke tests for Bash and Zsh**

Run: `test_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; mkdir -p "$test_home"; HOME="$test_home" bash scripts/setup status`
Expected: command runs without mutating unmanaged files

Run: `test_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; zdotdir="$test_home/zdotdir"; mkdir -p "$zdotdir"; HOME="$test_home" ZDOTDIR="$zdotdir" zsh -fc 'bash scripts/setup status >/dev/null'`
Expected: the setup command can run from a Zsh-driven environment without shell-specific wrapper failures

- [ ] **Step 2: Run a controlled init review flow**

Run: `test_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; HOME="$test_home" bash scripts/setup init`
Expected: review artifacts appear under `tmp/reviews/` and no home entry file is modified before confirmation

Run: `test_home="/home/chenpeng/coding/repo/shell-setup-kit/tmp/test-home"; zdotdir="$test_home/zdotdir"; mkdir -p "$zdotdir"; printf '# existing zshrc\n' >"$zdotdir/.zshrc"; HOME="$test_home" ZDOTDIR="$zdotdir" bash scripts/setup init`
Expected: review artifacts include Zsh-related candidates or diffs, and the existing `ZDOTDIR/.zshrc` is not modified before confirmation

- [ ] **Step 3: Run formatter and shell checks**

Run: `bash -n install.sh uninstall.sh scripts/setup scripts/apply-plan.sh`
Expected: no syntax errors

Run: `shellcheck install.sh uninstall.sh scripts/setup scripts/apply-plan.sh`
Expected: no actionable shellcheck findings

- [ ] **Step 4: Update operator docs after verified behavior**

Document the supported commands, review flow, rollback model, and known limitations.
