# TASK STATUS

## Current Truth

- The repo currently ships a working Bash-first installer and uninstaller with managed-state tracking.
- A new Bash + Zsh redesign has been discussed and approved at the design level.
- The redesign intentionally keeps shell execution in shell scripts while moving planning and review generation into Python.
- The redesign now has a uv-managed Python command scaffold plus manifest-backed profile loading, host detection, local state helpers, plan serialization, a generated safe apply path for managed blocks, machine-readable review metadata, a real repo-owned `config/` asset layer, an `init` scan/review flow with preview manifests plus per-shell plan objects that can be applied with an explicit shell selection, a `sync pull` flow that diffs machine candidates against those assets, and a `sync review` flow that can apply approved decisions back into repo assets with structured conflict context.

## Latest Verified Results

- Existing repo guidance and task docs were reviewed before rewriting the design baseline.
- Current user shell state was sampled:
  - Bash already uses `~/.bashrc.d` and a shared `~/.shell_common` pattern.
  - Zsh currently keeps hooks and `powerlevel10k` loading directly in `~/.zshrc`.
- The approved direction is:
  - repo-owned shared plus shell-specific config
  - profile plus capability manifests
  - `init` as a half-managed migration flow
  - `sync push` and `sync pull` as separate operations
  - review artifacts before high-risk apply
- Phase 1 implementation is in place:
  - `scripts/setup` dispatches through `uv run` to `python -m shell_setup_kit.cli`
  - `src/shell_setup_kit/` provides CLI plus manifest, profile, host-detection, state, plan, apply, scan, and review modules
  - `src/shell_setup_kit/review.py` can materialize minimal review directories for `sync push`, `sync pull`, `sync review`, and `init`, including `review-metadata.json`
  - `manifests/` now contains `wsl-main`, `shell-core`, `bash`, and `zsh`
  - `config/` now contains shared, Bash-specific, and Zsh-specific repo-owned shell assets for reverse-sync comparison
  - `runtime/templates/` now contains managed block templates for Bash and Zsh
  - `status` resolves and prints the active read-only profile bundle, detected host, and current applied-state summary
  - `init --review-dir <dir>` can now scan temp-safe `bashrc` and `zshrc` inputs, then emit `summary.md`, candidate fragment files, entry-file diffs, previewed entry files, `review-metadata.json`, `init-preview.json`, and per-shell managed-block plan files
  - `sync push` can now generate a serialized managed-block plan for a chosen shell and temp-safe target path
  - `sync push --review-dir <dir>` can now emit `summary.md`, `review-metadata.json`, and `managed-block-plan.json`
  - `sync pull --review-dir <dir>` can now scan known collectible Bash and Zsh regions, classify shared snippets onto `config/shared/*.sh`, and emit candidate fragment files, additive diffs against real repo assets, `review-metadata.json`, and `pull-preview.json` without touching repo-owned files
  - `sync review --review-dir <dir>` can now read a `sync pull` directory and emit `sync-review-summary.md` plus `decision-template.json` for explicit operator decisions
  - conflict entries in `decision-template.json` now include `conflict_details` with candidate/existing snippets and candidate/existing line ranges for alias and function mismatches
  - function conflict line-range parsing now ignores braces inside comments/quoted text, so `conflict_details` for multiline function blocks keep full snippet boundaries
  - alias comparison now treats comment-only differences as equivalent definitions, so semantically identical aliases no longer escalate to `conflict`
  - a reviewer-agent pass was rerun after fixes and reported no remaining critical/high/medium/low findings for the updated files
  - `sync review --review-dir <dir> --apply-approved` can now write approved decisions back into repo-owned `config/` files with `accept` (merge), `replace`, and `remove` semantics, refresh review patch files, and fail fast when any `pending-review` entry still lacks a decision
  - `apply --plan <file>` or `apply --review-dir <dir>` can consume generated planning output, replace marked sections, and back up target files in temp-safe tests
  - `apply --review-dir <init dir> --shell <bash|zsh>` now resolves the matching per-shell init plan instead of requiring a separate manual plan step
- Verification completed:
  - `uv run python -m unittest discover -s tests -v`
  - `bash -n scripts/setup`
  - `bash scripts/setup init --profile wsl-main --bashrc-path <tmp bashrc> --zshrc-path <tmp zshrc> --review-dir <tmp review>`
  - `bash scripts/setup status`
  - `bash scripts/setup sync push ... --plan-out <tmp plan>`
  - `bash scripts/setup sync push ... --review-dir <tmp review>`
  - `bash scripts/setup sync pull --profile wsl-main --bashrc-path <tmp bashrc> --zshrc-path <tmp zshrc> --review-dir <tmp review>`
  - `bash scripts/setup sync review --review-dir <tmp review>`
  - `bash scripts/setup sync review --review-dir <tmp review> --apply-approved`
  - `bash scripts/setup apply --plan <tmp plan>`
  - `bash scripts/setup apply --review-dir <tmp review>`
  - `bash scripts/setup apply --review-dir <tmp init-review> --shell bash`

## Open Items

- Expand the CLI from single-plan commands to real multi-step plan and review flows.
- Expand `init` candidate extraction beyond the current known-pattern line and block scan.
- Expand review-artifact generation beyond the current minimal summaries, metadata, preview manifests, candidate snippets, additive repo diffs, decision templates, decision-apply summaries, and the current per-shell managed-block plan files.
- Introduce broader config asset deployment and managed file application without regressing the current Bash installer path.

## Caveats

- Existing Bash installer behavior is still the only implemented path.
- The new command surface is still narrow; only `status`, `init` scan/review, `sync push` plan generation, `sync pull` review generation, `sync review` decision generation and approved-decision apply, and `apply` for direct plans, `sync push` review dirs, or `init` review dirs with explicit `--shell` are implemented.
- Review directories exist only for the current `init`, `sync push`, and `sync pull` happy paths; rollback is still missing.
- `init` review directories are only applicable when the operator passes `--shell bash` or `--shell zsh`; the tool still refuses to guess.
- `sync review --apply-approved` now supports merge/replace/remove for candidate snippets, but it still does not support line-level conflict resolution; `sync pull` still uses simple snippet classification heuristics instead of a richer config-aware parser.
- `sync review` now marks alias/function definition mismatches as `conflict`, and `sync review --apply-approved` rejects `accept` on those entries; conflict context now includes line ranges and snippets, but line-level conflict resolution is still not implemented.

## Next Handoff

- Continue with either rollback metadata and restore wiring for `sync review --apply-approved`, or broader `init` and `sync pull` candidate extraction beyond the current known-pattern scan.
