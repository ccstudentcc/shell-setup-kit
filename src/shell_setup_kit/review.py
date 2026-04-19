from __future__ import annotations

from dataclasses import asdict, dataclass
from difflib import unified_diff
import json
from pathlib import Path

from .plan import ManagedBlockPlan, write_managed_block_plan


@dataclass(frozen=True)
class ReviewMetadata:
    kind: str
    profile: str
    plan_file: str | None
    details_file: str | None


@dataclass(frozen=True)
class InitPreview:
    profile: str
    bashrc_path: str | None
    zshrc_path: str | None
    bash_plan_file: str | None
    zsh_plan_file: str | None


@dataclass(frozen=True)
class PullPreview:
    profile: str
    bashrc_path: str | None
    zshrc_path: str | None
    proposed_shared_env_repo_path: str
    proposed_shared_aliases_repo_path: str
    proposed_shared_functions_repo_path: str
    proposed_bash_repo_path: str
    proposed_zsh_repo_path: str


@dataclass(frozen=True)
class SyncReviewApplyResult:
    summary_path: Path
    files_updated: int
    accepted: int
    replaced: int
    removed: int
    rejected: int
    deferred: int


@dataclass(frozen=True)
class SymbolDefinition:
    name: str
    snippet: str
    start_line: int
    end_line: int


def write_review_metadata(path: Path, metadata: ReviewMetadata) -> None:
    path.write_text(json.dumps(asdict(metadata), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_review_metadata(path: Path) -> ReviewMetadata:
    data = json.loads(path.read_text(encoding="utf-8"))
    kind = _require_string(data, "kind", path)
    profile = _require_string(data, "profile", path)
    plan_file = data.get("plan_file")
    if plan_file is not None and (not isinstance(plan_file, str) or not plan_file):
        raise ValueError(f"{path}: invalid optional string field 'plan_file'")
    details_file = data.get("details_file")
    if details_file is not None and (not isinstance(details_file, str) or not details_file):
        raise ValueError(f"{path}: invalid optional string field 'details_file'")
    return ReviewMetadata(kind=kind, profile=profile, plan_file=plan_file, details_file=details_file)


def read_init_preview(path: Path) -> InitPreview:
    data = json.loads(path.read_text(encoding="utf-8"))
    profile = _require_string(data, "profile", path)
    bashrc_path = _optional_string(data, "bashrc_path", path)
    zshrc_path = _optional_string(data, "zshrc_path", path)
    bash_plan_file = _optional_string(data, "bash_plan_file", path)
    zsh_plan_file = _optional_string(data, "zsh_plan_file", path)
    return InitPreview(
        profile=profile,
        bashrc_path=bashrc_path,
        zshrc_path=zshrc_path,
        bash_plan_file=bash_plan_file,
        zsh_plan_file=zsh_plan_file,
    )


def read_pull_preview(path: Path) -> PullPreview:
    data = json.loads(path.read_text(encoding="utf-8"))
    return PullPreview(
        profile=_require_string(data, "profile", path),
        bashrc_path=_optional_string(data, "bashrc_path", path),
        zshrc_path=_optional_string(data, "zshrc_path", path),
        proposed_shared_env_repo_path=_require_string(data, "proposed_shared_env_repo_path", path),
        proposed_shared_aliases_repo_path=_require_string(data, "proposed_shared_aliases_repo_path", path),
        proposed_shared_functions_repo_path=_require_string(data, "proposed_shared_functions_repo_path", path),
        proposed_bash_repo_path=_require_string(data, "proposed_bash_repo_path", path),
        proposed_zsh_repo_path=_require_string(data, "proposed_zsh_repo_path", path),
    )


def write_push_review_artifacts(
    review_dir: Path,
    *,
    profile_name: str,
    plan: ManagedBlockPlan,
) -> Path:
    review_dir.mkdir(parents=True, exist_ok=True)
    plan_path = review_dir / "managed-block-plan.json"
    summary_path = review_dir / "summary.md"
    metadata_path = review_dir / "review-metadata.json"

    write_managed_block_plan(plan_path, plan)
    write_review_metadata(
        metadata_path,
        ReviewMetadata(
            kind="sync-push",
            profile=profile_name,
            plan_file=plan_path.name,
            details_file=None,
        ),
    )
    summary_path.write_text(
        "\n".join(
            [
                "# Sync Push Review",
                "",
                f"- profile: `{profile_name}`",
                f"- shell: `{plan.shell}`",
                f"- target: `{plan.target_path}`",
                f"- managed source: `{plan.managed_source}`",
                f"- backup root: `{plan.backup_root}`",
                f"- plan id: `{plan.plan_id}`",
                f"- plan file: `{plan_path.name}`",
                f"- metadata file: `{metadata_path.name}`",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return plan_path


def write_pull_review_artifacts(
    review_dir: Path,
    *,
    repo_root: Path,
    profile_name: str,
    bashrc_path: Path | None,
    zshrc_path: Path | None,
    shared_env_repo_path: str,
    shared_aliases_repo_path: str,
    shared_functions_repo_path: str,
    bash_repo_path: str,
    zsh_repo_path: str,
    shared_candidates: tuple[str, ...],
    bash_candidates: tuple[str, ...],
    zsh_candidates: tuple[str, ...],
) -> None:
    review_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = review_dir / "review-metadata.json"
    preview_path = review_dir / "pull-preview.json"
    summary_path = review_dir / "summary.md"
    shared_path = review_dir / "candidate-shared.sh"
    shared_env_path = review_dir / "candidate-shared-env.sh"
    shared_aliases_path = review_dir / "candidate-shared-aliases.sh"
    shared_functions_path = review_dir / "candidate-shared-functions.sh"
    bash_path = review_dir / "candidate-bash.sh"
    zsh_path = review_dir / "candidate-zsh.sh"
    shared_env_patch_path = review_dir / "shared-env.patch"
    shared_aliases_patch_path = review_dir / "shared-aliases.patch"
    shared_functions_patch_path = review_dir / "shared-functions.patch"
    bash_patch_path = review_dir / "bash-repo.patch"
    zsh_patch_path = review_dir / "zsh-repo.patch"

    env_candidates, alias_candidates, function_candidates = _split_shared_candidates(shared_candidates)

    _write_candidate_file(shared_path, shared_candidates)
    env_text = _write_candidate_file(shared_env_path, env_candidates)
    alias_text = _write_candidate_file(shared_aliases_path, alias_candidates)
    function_text = _write_candidate_file(shared_functions_path, function_candidates)
    bash_text = _write_candidate_file(bash_path, bash_candidates)
    zsh_text = _write_candidate_file(zsh_path, zsh_candidates)

    shared_env_patch_path.write_text(
        _make_repo_patch(repo_root, shared_env_repo_path, env_text),
        encoding="utf-8",
    )
    shared_aliases_patch_path.write_text(
        _make_repo_patch(repo_root, shared_aliases_repo_path, alias_text),
        encoding="utf-8",
    )
    shared_functions_patch_path.write_text(
        _make_repo_patch(repo_root, shared_functions_repo_path, function_text),
        encoding="utf-8",
    )
    bash_patch_path.write_text(_make_repo_patch(repo_root, bash_repo_path, bash_text), encoding="utf-8")
    zsh_patch_path.write_text(_make_repo_patch(repo_root, zsh_repo_path, zsh_text), encoding="utf-8")

    write_review_metadata(
        metadata_path,
        ReviewMetadata(
            kind="sync-pull",
            profile=profile_name,
            plan_file=None,
            details_file=preview_path.name,
        ),
    )
    preview_path.write_text(
        json.dumps(
            {
                "profile": profile_name,
                "bashrc_path": str(bashrc_path) if bashrc_path is not None else None,
                "zshrc_path": str(zshrc_path) if zshrc_path is not None else None,
                "shared_candidates_count": len(shared_candidates),
                "shared_env_candidates_count": len(env_candidates),
                "shared_aliases_candidates_count": len(alias_candidates),
                "shared_functions_candidates_count": len(function_candidates),
                "bash_candidates_count": len(bash_candidates),
                "zsh_candidates_count": len(zsh_candidates),
                "shared_candidates_file": shared_path.name,
                "shared_env_candidates_file": shared_env_path.name,
                "shared_aliases_candidates_file": shared_aliases_path.name,
                "shared_functions_candidates_file": shared_functions_path.name,
                "bash_candidates_file": bash_path.name,
                "zsh_candidates_file": zsh_path.name,
                "shared_env_patch_file": shared_env_patch_path.name,
                "shared_aliases_patch_file": shared_aliases_patch_path.name,
                "shared_functions_patch_file": shared_functions_patch_path.name,
                "bash_patch_file": bash_patch_path.name,
                "zsh_patch_file": zsh_patch_path.name,
                "proposed_shared_env_repo_path": shared_env_repo_path,
                "proposed_shared_aliases_repo_path": shared_aliases_repo_path,
                "proposed_shared_functions_repo_path": shared_functions_repo_path,
                "proposed_bash_repo_path": bash_repo_path,
                "proposed_zsh_repo_path": zsh_repo_path,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    summary_path.write_text(
        "\n".join(
            [
                "# Sync Pull Review",
                "",
                f"- profile: `{profile_name}`",
                f"- bashrc path: `{bashrc_path}`" if bashrc_path is not None else "- bashrc path: `none`",
                f"- zshrc path: `{zshrc_path}`" if zshrc_path is not None else "- zshrc path: `none`",
                f"- shared env candidates: `{len(env_candidates)}` -> `{shared_env_repo_path}`",
                f"- shared aliases candidates: `{len(alias_candidates)}` -> `{shared_aliases_repo_path}`",
                f"- shared functions candidates: `{len(function_candidates)}` -> `{shared_functions_repo_path}`",
                f"- bash candidates: `{len(bash_candidates)}` -> `{bash_repo_path}`",
                f"- zsh candidates: `{len(zsh_candidates)}` -> `{zsh_repo_path}`",
                "",
                "Generated files:",
                "- `candidate-shared.sh`",
                "- `candidate-shared-env.sh`",
                "- `candidate-shared-aliases.sh`",
                "- `candidate-shared-functions.sh`",
                "- `candidate-bash.sh`",
                "- `candidate-zsh.sh`",
                "- `shared-env.patch`",
                "- `shared-aliases.patch`",
                "- `shared-functions.patch`",
                "- `bash-repo.patch`",
                "- `zsh-repo.patch`",
                "- `pull-preview.json`",
                "- `review-metadata.json`",
                "",
            ]
        ),
        encoding="utf-8",
    )


def write_sync_review_artifacts(review_dir: Path, *, repo_root: Path) -> None:
    metadata = read_review_metadata(review_dir / "review-metadata.json")
    if metadata.kind != "sync-pull" or metadata.details_file is None:
        raise ValueError(f"{review_dir}: sync review requires a sync-pull review directory")

    preview = read_pull_preview(review_dir / metadata.details_file)
    entries = [
        _decision_entry(
            repo_root=repo_root,
            review_dir=review_dir,
            entry_id="shared-env",
            repo_path=preview.proposed_shared_env_repo_path,
            candidate_file="candidate-shared-env.sh",
            patch_file="shared-env.patch",
        ),
        _decision_entry(
            repo_root=repo_root,
            review_dir=review_dir,
            entry_id="shared-aliases",
            repo_path=preview.proposed_shared_aliases_repo_path,
            candidate_file="candidate-shared-aliases.sh",
            patch_file="shared-aliases.patch",
        ),
        _decision_entry(
            repo_root=repo_root,
            review_dir=review_dir,
            entry_id="shared-functions",
            repo_path=preview.proposed_shared_functions_repo_path,
            candidate_file="candidate-shared-functions.sh",
            patch_file="shared-functions.patch",
        ),
        _decision_entry(
            repo_root=repo_root,
            review_dir=review_dir,
            entry_id="bash-interactive",
            repo_path=preview.proposed_bash_repo_path,
            candidate_file="candidate-bash.sh",
            patch_file="bash-repo.patch",
        ),
        _decision_entry(
            repo_root=repo_root,
            review_dir=review_dir,
            entry_id="zsh-interactive",
            repo_path=preview.proposed_zsh_repo_path,
            candidate_file="candidate-zsh.sh",
            patch_file="zsh-repo.patch",
        ),
    ]

    decision_template_path = review_dir / "decision-template.json"
    summary_path = review_dir / "sync-review-summary.md"

    decision_template_path.write_text(
        json.dumps(
            {
                "kind": "sync-review",
                "source_kind": metadata.kind,
                "profile": preview.profile,
                "entries": entries,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    summary_lines = [
        "# Sync Review",
        "",
        f"- profile: `{preview.profile}`",
        f"- source review dir: `{review_dir}`",
        "",
    ]
    for entry in entries:
        summary_lines.append(
            f"- `{entry['id']}`: `{entry['status']}` -> `{entry['repo_path']}` via `{entry['patch_file']}`"
        )
    summary_lines.append("")
    summary_lines.append("Edit `decision-template.json`, then run `setup sync review --review-dir <dir> --apply-approved`.")
    summary_lines.append("")
    summary_path.write_text("\n".join(summary_lines), encoding="utf-8")


def apply_sync_review_decisions(
    review_dir: Path,
    *,
    repo_root: Path,
    decision_file: Path | None = None,
) -> SyncReviewApplyResult:
    metadata = read_review_metadata(review_dir / "review-metadata.json")
    if metadata.kind != "sync-pull":
        raise ValueError(f"{review_dir}: apply-approved requires sync-pull review metadata")

    decision_path = decision_file if decision_file is not None else (review_dir / "decision-template.json")
    if not decision_path.is_absolute():
        decision_path = review_dir / decision_path
    payload = json.loads(decision_path.read_text(encoding="utf-8"))
    if payload.get("kind") != "sync-review":
        raise ValueError(f"{decision_path}: invalid sync review decision file")
    entries = payload.get("entries")
    if not isinstance(entries, list):
        raise ValueError(f"{decision_path}: missing entries list")

    files_updated = 0
    accepted = 0
    replaced = 0
    removed = 0
    rejected = 0
    deferred = 0

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"{decision_path}: entry {index} must be an object")
        entry_id = _require_dict_string(entry, "id", decision_path)
        repo_path = _require_dict_string(entry, "repo_path", decision_path)
        candidate_file = _require_dict_string(entry, "candidate_file", decision_path)
        patch_file = _require_dict_string(entry, "patch_file", decision_path)
        status = _require_dict_string(entry, "status", decision_path)
        decision = entry.get("decision")
        if decision is not None and decision not in {"accept", "replace", "remove", "reject", "defer"}:
            raise ValueError(f"{decision_path}: entry '{entry_id}' has invalid decision '{decision}'")
        if status in {"pending-review", "conflict"} and decision is None:
            raise ValueError(f"{decision_path}: entry '{entry_id}' requires explicit decision")
        if status == "conflict" and decision == "accept":
            raise ValueError(
                f"{decision_path}: entry '{entry_id}' is conflict; use replace/remove/reject/defer instead of accept"
            )

        candidate_text = (review_dir / candidate_file).read_text(encoding="utf-8")
        patch_path = review_dir / patch_file
        removed_by_decision = False

        if decision == "accept" and candidate_text.strip():
            target_path = _resolve_repo_target(repo_root, repo_path)
            before = target_path.read_text(encoding="utf-8") if target_path.exists() else ""
            after = _merge_candidate_text(before, candidate_text)
            if after != before:
                target_path.parent.mkdir(parents=True, exist_ok=True)
                target_path.write_text(after, encoding="utf-8")
                files_updated += 1
            accepted += 1
        elif decision == "replace":
            target_path = _resolve_repo_target(repo_root, repo_path)
            before = target_path.read_text(encoding="utf-8") if target_path.exists() else ""
            after = _normalize_text(candidate_text)
            if after != before:
                target_path.parent.mkdir(parents=True, exist_ok=True)
                target_path.write_text(after, encoding="utf-8")
                files_updated += 1
            replaced += 1
        elif decision == "remove":
            target_path = _resolve_repo_target(repo_root, repo_path)
            before = target_path.read_text(encoding="utf-8") if target_path.exists() else ""
            after = _remove_candidate_text(before, candidate_text)
            removed_by_decision = False
            if after != before:
                target_path.parent.mkdir(parents=True, exist_ok=True)
                target_path.write_text(after, encoding="utf-8")
                files_updated += 1
                removed += 1
                removed_by_decision = True
        elif decision == "reject":
            rejected += 1
        elif decision == "defer":
            deferred += 1

        patch_text = _make_repo_patch(repo_root, repo_path, candidate_text)
        patch_path.write_text(patch_text, encoding="utf-8")
        if decision == "replace":
            entry["status"] = "replaced-by-decision"
        elif decision == "remove" and removed_by_decision:
            entry["status"] = "removed-by-decision"
        elif decision == "reject":
            entry["status"] = "rejected-by-decision"
        elif decision == "defer":
            entry["status"] = "deferred-by-decision"
        else:
            entry["status"] = _status_from_candidate_and_patch(candidate_text, patch_text)

    decision_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary_path = review_dir / "sync-review-apply-summary.md"
    summary_path.write_text(
        "\n".join(
            [
                "# Sync Review Apply",
                "",
                f"- files updated: `{files_updated}`",
                f"- accepted: `{accepted}`",
                f"- replaced: `{replaced}`",
                f"- removed: `{removed}`",
                f"- rejected: `{rejected}`",
                f"- deferred: `{deferred}`",
                "",
                f"- decision file: `{decision_path}`",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return SyncReviewApplyResult(
        summary_path=summary_path,
        files_updated=files_updated,
        accepted=accepted,
        replaced=replaced,
        removed=removed,
        rejected=rejected,
        deferred=deferred,
    )


def write_init_review_artifacts(
    review_dir: Path,
    *,
    profile_name: str,
    bashrc_path: Path | None,
    zshrc_path: Path | None,
    bash_before: str,
    bash_after: str,
    zsh_before: str,
    zsh_after: str,
    shared_candidates: tuple[str, ...],
    bash_candidates: tuple[str, ...],
    zsh_candidates: tuple[str, ...],
    bash_plan: ManagedBlockPlan | None = None,
    zsh_plan: ManagedBlockPlan | None = None,
) -> None:
    review_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = review_dir / "review-metadata.json"
    preview_path = review_dir / "init-preview.json"
    bash_preview_path = review_dir / "bashrc.preview"
    zsh_preview_path = review_dir / "zshrc.preview"
    shared_path = review_dir / "candidate-shared.sh"
    bash_path = review_dir / "candidate-bash.sh"
    zsh_path = review_dir / "candidate-zsh.sh"
    bash_diff_path = review_dir / "bashrc.diff"
    zsh_diff_path = review_dir / "zshrc.diff"
    bash_plan_path = review_dir / "bash-managed-block-plan.json"
    zsh_plan_path = review_dir / "zsh-managed-block-plan.json"

    _write_candidate_file(shared_path, shared_candidates)
    _write_candidate_file(bash_path, bash_candidates)
    _write_candidate_file(zsh_path, zsh_candidates)
    bash_preview_path.write_text(bash_after, encoding="utf-8")
    zsh_preview_path.write_text(zsh_after, encoding="utf-8")
    if bash_plan is not None:
        write_managed_block_plan(bash_plan_path, bash_plan)
    if zsh_plan is not None:
        write_managed_block_plan(zsh_plan_path, zsh_plan)
    write_review_metadata(
        metadata_path,
        ReviewMetadata(
            kind="init",
            profile=profile_name,
            plan_file=None,
            details_file=preview_path.name,
        ),
    )

    bash_diff_path.write_text(
        _make_diff("bashrc", bash_before, bash_after),
        encoding="utf-8",
    )
    zsh_diff_path.write_text(
        _make_diff("zshrc", zsh_before, zsh_after),
        encoding="utf-8",
    )
    preview_path.write_text(
        json.dumps(
            {
                "profile": profile_name,
                "bashrc_path": str(bashrc_path) if bashrc_path is not None else None,
                "zshrc_path": str(zshrc_path) if zshrc_path is not None else None,
                "shared_candidates_count": len(shared_candidates),
                "bash_candidates_count": len(bash_candidates),
                "zsh_candidates_count": len(zsh_candidates),
                "shared_candidates_file": shared_path.name,
                "bash_candidates_file": bash_path.name,
                "zsh_candidates_file": zsh_path.name,
                "bash_diff_file": bash_diff_path.name,
                "zsh_diff_file": zsh_diff_path.name,
                "bash_preview_file": bash_preview_path.name,
                "zsh_preview_file": zsh_preview_path.name,
                "bash_plan_file": bash_plan_path.name if bash_plan is not None else None,
                "zsh_plan_file": zsh_plan_path.name if zsh_plan is not None else None,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    summary_lines = [
        "# Init Review",
        "",
        f"- profile: `{profile_name}`",
        f"- bashrc path: `{bashrc_path}`" if bashrc_path is not None else "- bashrc path: `none`",
        f"- zshrc path: `{zshrc_path}`" if zshrc_path is not None else "- zshrc path: `none`",
        f"- shared candidates: `{len(shared_candidates)}`",
        f"- bash candidates: `{len(bash_candidates)}`",
        f"- zsh candidates: `{len(zsh_candidates)}`",
        "",
        "Generated files:",
        "- `candidate-shared.sh`",
        "- `candidate-bash.sh`",
        "- `candidate-zsh.sh`",
        "- `bashrc.diff`",
        "- `zshrc.diff`",
        "- `bashrc.preview`",
        "- `zshrc.preview`",
        "- `bash-managed-block-plan.json`",
        "- `zsh-managed-block-plan.json`",
        "- `init-preview.json`",
        "- `review-metadata.json`",
        "",
    ]
    (review_dir / "summary.md").write_text("\n".join(summary_lines), encoding="utf-8")


def _write_candidate_file(path: Path, candidates: tuple[str, ...]) -> str:
    rendered = _render_candidate_text(candidates)
    path.write_text(rendered, encoding="utf-8")
    return rendered


def _make_diff(name: str, before: str, after: str) -> str:
    diff = unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile=f"{name}.before",
        tofile=f"{name}.after",
    )
    return "".join(diff)


def _make_repo_patch(repo_root: Path, repo_path: str, candidate_text: str) -> str:
    target_path = _resolve_repo_target(repo_root, repo_path)
    before = target_path.read_text(encoding="utf-8") if target_path.exists() else ""
    after = _merge_candidate_text(before, candidate_text)
    return _make_diff(repo_path, before, after)


def _render_candidate_text(candidates: tuple[str, ...]) -> str:
    if not candidates:
        return ""
    return "\n\n".join(candidates).rstrip() + "\n"


def _normalize_text(text: str) -> str:
    if not text.strip():
        return ""
    return text.rstrip("\n") + "\n"


def _merge_candidate_text(existing_text: str, candidate_text: str) -> str:
    merged = existing_text.rstrip("\n")
    current_text = existing_text
    for block in _split_candidate_blocks(candidate_text):
        if _candidate_block_already_present(current_text, block):
            continue
        if merged:
            merged = merged + "\n\n" + block
        else:
            merged = block
        current_text = _normalize_text(merged)
    if not merged:
        return ""
    return merged.rstrip("\n") + "\n"


def _remove_candidate_text(existing_text: str, candidate_text: str) -> str:
    current_lines = existing_text.splitlines()
    for block in _split_candidate_blocks(candidate_text):
        block_lines = block.splitlines()
        if not block_lines:
            continue

        if len(block_lines) == 1:
            block_line = block_lines[0].strip()
            current_lines = [line for line in current_lines if line.strip() != block_line]
            continue

        current_lines = _remove_line_block(current_lines, block_lines)

    cleaned = "\n".join(current_lines)
    while "\n\n\n" in cleaned:
        cleaned = cleaned.replace("\n\n\n", "\n\n")
    return _normalize_text(cleaned)


def _remove_line_block(lines: list[str], block_lines: list[str]) -> list[str]:
    if len(block_lines) > len(lines):
        return lines
    index = 0
    while index <= len(lines) - len(block_lines):
        window = lines[index : index + len(block_lines)]
        if window == block_lines:
            return lines[:index] + lines[index + len(block_lines) :]
        index += 1
    return lines


def _split_candidate_blocks(candidate_text: str) -> tuple[str, ...]:
    if not candidate_text.strip():
        return ()
    return tuple(block.strip() for block in candidate_text.strip().split("\n\n") if block.strip())


def _candidate_block_already_present(existing_text: str, candidate_block: str) -> bool:
    if candidate_block in existing_text:
        return True

    alias_candidates = _extract_alias_map(candidate_block)
    if alias_candidates and len(alias_candidates) == 1:
        candidate_alias = next(iter(alias_candidates.values()))
        existing_alias = _extract_alias_map(existing_text).get(candidate_alias.name)
        if existing_alias is not None and _alias_definitions_equal(existing_alias, candidate_alias):
            return True

    function_candidates = _extract_function_map(candidate_block)
    if function_candidates and len(function_candidates) == 1:
        candidate_function = next(iter(function_candidates.values()))
        existing_function = _extract_function_map(existing_text).get(candidate_function.name)
        if existing_function is not None and existing_function.snippet.strip() == candidate_function.snippet.strip():
            return True

    return False


def _split_shared_candidates(shared_candidates: tuple[str, ...]) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    env_candidates: list[str] = []
    alias_candidates: list[str] = []
    function_candidates: list[str] = []
    for candidate in shared_candidates:
        stripped = candidate.strip()
        if stripped.startswith("alias "):
            alias_candidates.append(candidate)
        elif "()" in stripped and "{" in stripped:
            function_candidates.append(candidate)
        else:
            env_candidates.append(candidate)
    return tuple(env_candidates), tuple(alias_candidates), tuple(function_candidates)


def _decision_entry(
    repo_root: Path,
    review_dir: Path,
    *,
    entry_id: str,
    repo_path: str,
    candidate_file: str,
    patch_file: str,
) -> dict[str, object]:
    candidate_text = (review_dir / candidate_file).read_text(encoding="utf-8")
    patch_text = (review_dir / patch_file).read_text(encoding="utf-8")
    repo_target = _resolve_repo_target(repo_root, repo_path)
    existing_text = repo_target.read_text(encoding="utf-8") if repo_target.exists() else ""
    if not candidate_text.strip():
        status = "no-candidates"
        conflict_details: tuple[dict[str, object], ...] = ()
    else:
        conflict_details = _detect_candidate_conflicts(existing_text, candidate_text)
        if conflict_details:
            status = "conflict"
        elif patch_text.strip():
            status = "pending-review"
        else:
            status = "already-present"
    payload: dict[str, object] = {
        "id": entry_id,
        "repo_path": repo_path,
        "candidate_file": candidate_file,
        "patch_file": patch_file,
        "status": status,
        "decision": None,
    }
    if conflict_details:
        payload["conflict_reasons"] = [str(detail["reason"]) for detail in conflict_details]
        payload["conflict_details"] = list(conflict_details)
    return payload


def _detect_candidate_conflicts(existing_text: str, candidate_text: str) -> tuple[dict[str, object], ...]:
    conflicts: list[dict[str, object]] = []
    seen_keys: set[tuple[str, str, str, str]] = set()
    existing_alias_map = _extract_alias_map(existing_text)
    candidate_alias_map = _extract_alias_map(candidate_text)
    for alias_name, candidate_definition in candidate_alias_map.items():
        existing_definition = existing_alias_map.get(alias_name)
        if existing_definition is None:
            continue
        if _alias_definitions_equal(existing_definition, candidate_definition):
            continue
        detail = _build_conflict_detail(
            symbol_type="alias",
            symbol_name=alias_name,
            candidate_definition=candidate_definition,
            existing_definition=existing_definition,
        )
        key = (
            str(detail["type"]),
            str(detail["name"]),
            str(detail["candidate_snippet"]),
            str(detail["existing_snippet"]),
        )
        if key in seen_keys:
            continue
        seen_keys.add(key)
        conflicts.append(detail)

    existing_functions = _extract_function_map(existing_text)
    candidate_functions = _extract_function_map(candidate_text)
    for function_name, candidate_definition in candidate_functions.items():
        existing_definition = existing_functions.get(function_name)
        if existing_definition is None:
            continue
        if existing_definition.snippet.strip() == candidate_definition.snippet.strip():
            continue
        detail = _build_conflict_detail(
            symbol_type="function",
            symbol_name=function_name,
            candidate_definition=candidate_definition,
            existing_definition=existing_definition,
        )
        key = (
            str(detail["type"]),
            str(detail["name"]),
            str(detail["candidate_snippet"]),
            str(detail["existing_snippet"]),
        )
        if key in seen_keys:
            continue
        seen_keys.add(key)
        conflicts.append(detail)

    return tuple(conflicts)


def _build_conflict_detail(
    *,
    symbol_type: str,
    symbol_name: str,
    candidate_definition: SymbolDefinition,
    existing_definition: SymbolDefinition,
) -> dict[str, object]:
    return {
        "type": symbol_type,
        "name": symbol_name,
        "reason": f"{symbol_type} '{symbol_name}' differs from existing definition",
        "candidate_start_line": candidate_definition.start_line,
        "candidate_end_line": candidate_definition.end_line,
        "existing_start_line": existing_definition.start_line,
        "existing_end_line": existing_definition.end_line,
        "candidate_snippet": candidate_definition.snippet,
        "existing_snippet": existing_definition.snippet,
    }


def _extract_alias_map(text: str) -> dict[str, SymbolDefinition]:
    import re

    alias_map: dict[str, SymbolDefinition] = {}
    pattern = re.compile(r"^alias\s+([A-Za-z_][A-Za-z0-9_]*)=")
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        match = pattern.match(stripped)
        if match is None:
            continue
        name = match.group(1)
        alias_map[name] = SymbolDefinition(
            name=name,
            snippet=stripped,
            start_line=line_number,
            end_line=line_number,
        )
    return alias_map


def _extract_function_map(text: str) -> dict[str, SymbolDefinition]:
    import re

    function_map: dict[str, SymbolDefinition] = {}
    lines = text.splitlines()
    pattern = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\(\)\s*\{")
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        match = pattern.match(stripped)
        if match is None:
            index += 1
            continue
        function_name = match.group(1)
        start_line = index + 1
        block_lines = [lines[index]]
        depth = _shell_brace_delta(lines[index])
        index += 1
        while index < len(lines):
            line = lines[index]
            block_lines.append(line)
            depth += _shell_brace_delta(line)
            index += 1
            if depth <= 0:
                break
        function_map[function_name] = SymbolDefinition(
            name=function_name,
            snippet="\n".join(block_lines).strip(),
            start_line=start_line,
            end_line=index,
        )
    return function_map


def _alias_definitions_equal(existing: SymbolDefinition, candidate: SymbolDefinition) -> bool:
    existing_value = _alias_value(existing.snippet)
    candidate_value = _alias_value(candidate.snippet)
    if existing_value is None or candidate_value is None:
        return existing.snippet.strip() == candidate.snippet.strip()
    return existing.name == candidate.name and existing_value == candidate_value


def _alias_value(snippet: str) -> str | None:
    import re

    match = re.match(r"^alias\s+([A-Za-z_][A-Za-z0-9_]*)=(.+)$", snippet.strip())
    if match is None:
        return None
    value = _strip_shell_comment(match.group(2)).strip()
    return value


def _strip_shell_comment(text: str) -> str:
    pieces: list[str] = []
    in_single = False
    in_double = False
    escape = False
    for char in text:
        if escape:
            pieces.append(char)
            escape = False
            continue
        if char == "\\" and not in_single:
            pieces.append(char)
            escape = True
            continue
        if char == "'" and not in_double:
            in_single = not in_single
            pieces.append(char)
            continue
        if char == '"' and not in_single:
            in_double = not in_double
            pieces.append(char)
            continue
        if char == "#" and not in_single and not in_double:
            break
        pieces.append(char)
    return "".join(pieces)


def _shell_brace_delta(line: str) -> int:
    visible = _strip_shell_comment(line)
    in_single = False
    in_double = False
    escape = False
    delta = 0
    for char in visible:
        if escape:
            escape = False
            continue
        if char == "\\" and not in_single:
            escape = True
            continue
        if char == "'" and not in_double:
            in_single = not in_single
            continue
        if char == '"' and not in_single:
            in_double = not in_double
            continue
        if in_single or in_double:
            continue
        if char == "{":
            delta += 1
        elif char == "}":
            delta -= 1
    return delta


def _status_from_candidate_and_patch(candidate_text: str, patch_text: str) -> str:
    if not candidate_text.strip():
        return "no-candidates"
    if patch_text.strip():
        return "pending-review"
    return "already-present"


def _resolve_repo_target(repo_root: Path, repo_path: str) -> Path:
    resolved_root = repo_root.resolve()
    target = (repo_root / repo_path).resolve()
    if target == resolved_root:
        return target
    if resolved_root not in target.parents:
        raise ValueError(f"repo path escapes repo root: {repo_path}")
    return target


def _require_dict_string(data: dict[str, object], key: str, path: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path}: entry field '{key}' must be a non-empty string")
    return value


def _require_string(data: dict, key: str, path: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path}: missing or invalid string field '{key}'")
    return value


def _optional_string(data: dict, key: str, path: Path) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path}: invalid optional string field '{key}'")
    return value
