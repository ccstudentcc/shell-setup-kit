from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

from .apply import apply_managed_block, render_managed_block
from .detect import detect_host
from .plan import (
    build_managed_block_plan,
    read_managed_block_plan,
    template_path_for_shell,
    write_managed_block_plan,
)
from .profiles import load_profile_bundle
from .review import (
    apply_sync_review_decisions,
    read_init_preview,
    read_review_metadata,
    write_init_review_artifacts,
    write_pull_review_artifacts,
    write_push_review_artifacts,
    write_sync_review_artifacts,
)
from .scan import scan_init_candidates
from .state import default_applied_state_path, read_applied_state


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="setup", description="shell-setup-kit command line interface")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=repo_root(),
        help="Path to the shell-setup-kit repository root",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Plan migration from the current machine")
    init_parser.add_argument("--profile", default="wsl-main", help="Profile name to resolve")
    init_parser.add_argument("--bashrc-path", type=Path, default=None, help="Path to the Bash entry file to scan")
    init_parser.add_argument("--zshrc-path", type=Path, default=None, help="Path to the Zsh entry file to scan")
    init_parser.add_argument("--review-dir", type=Path, required=True, help="Path to write the init review directory")
    init_parser.set_defaults(handler=handle_init)

    sync_parser = subparsers.add_parser("sync", help="Synchronize repo and machine state")
    sync_subparsers = sync_parser.add_subparsers(dest="sync_command", required=True)
    push_parser = sync_subparsers.add_parser("push", help="Plan repo-managed push state")
    push_parser.add_argument("--profile", default="wsl-main", help="Profile name to resolve")
    push_parser.add_argument("--shell", choices=("bash", "zsh"), required=True, help="Shell to plan for")
    push_parser.add_argument("--target-path", required=True, help="Target entry file path")
    push_parser.add_argument("--backup-root", required=True, help="Backup directory path")
    push_parser.add_argument("--plan-out", type=Path, default=None, help="Path to write the generated plan")
    push_parser.add_argument("--review-dir", type=Path, default=None, help="Optional review directory to materialize")
    push_parser.add_argument("--plan-id", default=None, help="Optional explicit plan identifier")
    push_parser.set_defaults(handler=handle_sync_push)

    pull_parser = sync_subparsers.add_parser("pull", help="Collect machine candidates into a review directory")
    pull_parser.add_argument("--profile", default="wsl-main", help="Profile name to resolve")
    pull_parser.add_argument("--bashrc-path", type=Path, default=None, help="Path to the Bash entry file to scan")
    pull_parser.add_argument("--zshrc-path", type=Path, default=None, help="Path to the Zsh entry file to scan")
    pull_parser.add_argument("--review-dir", type=Path, required=True, help="Path to write the pull review directory")
    pull_parser.set_defaults(handler=handle_sync_pull)

    review_parser = sync_subparsers.add_parser("review", help="Sync review flow")
    review_parser.add_argument("--review-dir", type=Path, required=True, help="Path to an existing sync pull review dir")
    review_parser.add_argument(
        "--apply-approved",
        action="store_true",
        help="Apply accepted decisions from decision-template.json back into repo assets",
    )
    review_parser.add_argument(
        "--decision-file",
        type=Path,
        default=None,
        help="Optional decision file path (default: <review-dir>/decision-template.json)",
    )
    review_parser.set_defaults(handler=handle_sync_review)

    status_parser = subparsers.add_parser("status", help="Show resolved profile state")
    status_parser.add_argument("--profile", default="wsl-main", help="Profile name to resolve")
    status_parser.set_defaults(handler=handle_status)

    apply_parser = subparsers.add_parser("apply", help="Apply an approved plan")
    apply_group = apply_parser.add_mutually_exclusive_group(required=True)
    apply_group.add_argument("--plan", type=Path, help="Path to a managed-block plan file")
    apply_group.add_argument("--review-dir", type=Path, help="Path to a review directory with metadata")
    apply_parser.add_argument(
        "--shell",
        choices=("bash", "zsh"),
        help="Shell plan to apply when the review directory contains init artifacts",
    )
    apply_parser.set_defaults(handler=handle_apply)

    rollback_parser = subparsers.add_parser("rollback", help="Rollback the last approved plan")
    rollback_parser.set_defaults(handler=handle_not_implemented)

    return parser


def handle_status(args: argparse.Namespace) -> int:
    loaded = load_profile_bundle(args.repo_root, args.profile)
    detected_host = detect_host()
    applied_state = read_applied_state(default_applied_state_path())

    print(f"profile: {loaded.profile.name}")
    print(f"profile host: {loaded.profile.host_kind}/{loaded.profile.host_distro}")
    print(f"detected host: {detected_host.kind}/{detected_host.distro}")
    print(f"shells: {', '.join(shell.name for shell in loaded.shells)}")
    print(f"capabilities: {', '.join(capability.name for capability in loaded.capabilities)}")
    if applied_state is None:
        print("applied state: none")
    else:
        print(
            "applied state: "
            f"profile={applied_state.profile} "
            f"capabilities={','.join(applied_state.capabilities)} "
            f"plan_id={applied_state.plan_id}"
        )
    return 0


def handle_init(args: argparse.Namespace) -> int:
    loaded = load_profile_bundle(args.repo_root, args.profile)
    scan_result = scan_init_candidates(args.bashrc_path, args.zshrc_path)

    bash_before = read_optional_text(args.bashrc_path)
    zsh_before = read_optional_text(args.zshrc_path)
    bash_after = bash_before
    zsh_after = zsh_before
    bash_plan = None
    zsh_plan = None

    for shell in loaded.shells:
        template_path = template_path_for_shell(args.repo_root, shell.name)
        managed_content = render_managed_block(template_path, managed_source=shell.managed_source)
        if shell.name == "bash" and args.bashrc_path is not None:
            bash_after = replace_preview(bash_before, managed_content)
            bash_plan = build_managed_block_plan(
                args.repo_root,
                profile_name=args.profile,
                shell_name="bash",
                target_path=str(args.bashrc_path),
                backup_root=str(args.review_dir / "backup"),
                plan_id=default_plan_id("init", "bash"),
            )
        if shell.name == "zsh" and args.zshrc_path is not None:
            zsh_after = replace_preview(zsh_before, managed_content)
            zsh_plan = build_managed_block_plan(
                args.repo_root,
                profile_name=args.profile,
                shell_name="zsh",
                target_path=str(args.zshrc_path),
                backup_root=str(args.review_dir / "backup"),
                plan_id=default_plan_id("init", "zsh"),
            )

    write_init_review_artifacts(
        args.review_dir,
        profile_name=args.profile,
        bashrc_path=args.bashrc_path,
        zshrc_path=args.zshrc_path,
        bash_before=bash_before,
        bash_after=bash_after,
        zsh_before=zsh_before,
        zsh_after=zsh_after,
        shared_candidates=scan_result.shared_candidates,
        bash_candidates=scan_result.bash_candidates,
        zsh_candidates=scan_result.zsh_candidates,
        bash_plan=bash_plan,
        zsh_plan=zsh_plan,
    )

    print(f"generated init review: {args.review_dir}")
    print(f"profile: {args.profile}")
    print(f"shared candidates: {len(scan_result.shared_candidates)}")
    print(f"bash candidates: {len(scan_result.bash_candidates)}")
    print(f"zsh candidates: {len(scan_result.zsh_candidates)}")
    return 0


def handle_not_implemented(args: argparse.Namespace) -> int:
    command = args.command
    if command == "sync":
        command = f"{command} {args.sync_command}"
    print(f"{command} is not implemented yet", file=sys.stderr)
    return 2


def handle_sync_push(args: argparse.Namespace) -> int:
    plan_id = args.plan_id or default_plan_id("sync-push", args.shell)
    plan_out = args.plan_out
    if plan_out is None and args.review_dir is None:
        raise SystemExit("sync push requires --plan-out or --review-dir")

    plan = build_managed_block_plan(
        args.repo_root,
        profile_name=args.profile,
        shell_name=args.shell,
        target_path=args.target_path,
        backup_root=args.backup_root,
        plan_id=plan_id,
    )
    if args.review_dir is not None:
        plan_path = write_push_review_artifacts(args.review_dir, profile_name=args.profile, plan=plan)
    else:
        write_managed_block_plan(plan_out, plan)
        plan_path = plan_out

    print(f"generated plan: {plan_path}")
    print(f"plan id: {plan.plan_id}")
    print(f"profile: {args.profile}")
    print(f"shell: {args.shell}")
    if args.review_dir is not None:
        print(f"review dir: {args.review_dir}")
    return 0


def handle_sync_pull(args: argparse.Namespace) -> int:
    loaded = load_profile_bundle(args.repo_root, args.profile)
    scan_result = scan_init_candidates(args.bashrc_path, args.zshrc_path)
    shared_env_repo_path = select_fragment_path(loaded, "shared", "env.sh")
    shared_aliases_repo_path = select_fragment_path(loaded, "shared", "aliases.sh")
    shared_functions_repo_path = select_fragment_path(loaded, "shared", "functions.sh")
    bash_repo_path = select_fragment_path(loaded, "bash", "interactive.sh")
    zsh_repo_path = select_fragment_path(loaded, "zsh", "interactive.zsh")
    write_pull_review_artifacts(
        args.review_dir,
        repo_root=args.repo_root,
        profile_name=args.profile,
        bashrc_path=args.bashrc_path,
        zshrc_path=args.zshrc_path,
        shared_env_repo_path=shared_env_repo_path,
        shared_aliases_repo_path=shared_aliases_repo_path,
        shared_functions_repo_path=shared_functions_repo_path,
        bash_repo_path=bash_repo_path,
        zsh_repo_path=zsh_repo_path,
        shared_candidates=scan_result.shared_candidates,
        bash_candidates=scan_result.bash_candidates,
        zsh_candidates=scan_result.zsh_candidates,
    )

    print(f"generated sync pull review: {args.review_dir}")
    print(f"profile: {args.profile}")
    print(f"shared candidates: {len(scan_result.shared_candidates)}")
    print(f"bash candidates: {len(scan_result.bash_candidates)}")
    print(f"zsh candidates: {len(scan_result.zsh_candidates)}")
    return 0


def handle_sync_review(args: argparse.Namespace) -> int:
    try:
        if args.apply_approved:
            result = apply_sync_review_decisions(
                args.review_dir,
                repo_root=args.repo_root,
                decision_file=args.decision_file,
            )
            print(f"applied sync review decisions: {result.summary_path}")
            print(f"files updated: {result.files_updated}")
            print(f"accepted: {result.accepted}")
            print(f"replaced: {result.replaced}")
            print(f"removed: {result.removed}")
            print(f"rejected: {result.rejected}")
            print(f"deferred: {result.deferred}")
            return 0

        write_sync_review_artifacts(args.review_dir, repo_root=args.repo_root)
    except ValueError as error:
        raise SystemExit(str(error)) from error

    print(f"generated sync review summary: {args.review_dir / 'sync-review-summary.md'}")
    print(f"decision template: {args.review_dir / 'decision-template.json'}")
    return 0


def handle_apply(args: argparse.Namespace) -> int:
    plan_path = args.plan
    if args.review_dir is not None:
        metadata = read_review_metadata(args.review_dir / "review-metadata.json")
        if metadata.kind == "sync-push":
            if metadata.plan_file is None:
                raise SystemExit("review dir is missing a plan file")
            plan_path = args.review_dir / metadata.plan_file
        elif metadata.kind == "init":
            if args.shell is None:
                raise SystemExit("apply --review-dir for init requires --shell {bash,zsh}")
            if metadata.details_file is None:
                raise SystemExit("init review dir is missing init-preview.json metadata")
            init_preview = read_init_preview(args.review_dir / metadata.details_file)
            plan_file = init_preview.bash_plan_file if args.shell == "bash" else init_preview.zsh_plan_file
            if plan_file is None:
                raise SystemExit(f"init review dir does not contain a {args.shell} plan")
            plan_path = args.review_dir / plan_file
        else:
            raise SystemExit(f"review dir is not directly applicable: {metadata.kind}")

    plan = read_managed_block_plan(plan_path)
    template_path = template_path_for_shell(args.repo_root, plan.shell)
    managed_content = render_managed_block(template_path, managed_source=plan.managed_source)
    backup_path = apply_managed_block(
        Path(plan.target_path),
        managed_content,
        backup_root=Path(plan.backup_root),
        begin_mark=plan.begin_mark,
        end_mark=plan.end_mark,
    )

    print(f"applied plan: {plan.plan_id}")
    print(f"plan file: {plan_path}")
    print(f"target: {plan.target_path}")
    print(f"backup: {backup_path if backup_path is not None else 'none'}")
    return 0


def default_plan_id(prefix: str, shell_name: str) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}-{shell_name}-{timestamp}"


def select_fragment_path(loaded, fragment_kind: str, file_name: str) -> str:
    for capability in loaded.capabilities:
        if fragment_kind == "shared":
            fragments = capability.shared_fragments
        elif fragment_kind == "bash":
            fragments = capability.bash_fragments
        elif fragment_kind == "zsh":
            fragments = capability.zsh_fragments
        else:
            raise ValueError(f"unsupported fragment kind '{fragment_kind}'")
        for fragment in fragments:
            if Path(fragment).name == file_name:
                return fragment
    raise SystemExit(f"profile does not declare {fragment_kind} fragment '{file_name}'")


def read_optional_text(path: Path | None) -> str:
    if path is None or not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def replace_preview(existing_text: str, managed_content: str) -> str:
    from .apply import replace_marked_block

    return replace_marked_block(existing_text, managed_content)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
