from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]


def create_temp_repo_root(temp_root: Path) -> Path:
    repo_root = temp_root / "repo-root"
    repo_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(REPO_ROOT / "manifests", repo_root / "manifests")
    shutil.copytree(REPO_ROOT / "config", repo_root / "config")
    return repo_root


class PullTest(unittest.TestCase):
    def test_sync_pull_writes_review_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            bashrc = temp_root / ".bashrc"
            zshrc = temp_root / ".zshrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text(
                "\n".join(
                    [
                        'if [ -f "$HOME/.shell_common" ]; then',
                        '  . "$HOME/.shell_common"',
                        "fi",
                        "alias la='ls -A'",
                        'eval "$(fnm env --shell bash)"',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            zshrc.write_text(
                "\n".join(
                    [
                        "autoload -Uz compinit",
                        "compinit",
                        'eval "$(atuin init zsh)"',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--zshrc-path",
                    str(zshrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("generated sync pull review:", result.stdout)
            self.assertTrue((review_dir / "summary.md").exists())
            self.assertTrue((review_dir / "pull-preview.json").exists())
            self.assertTrue((review_dir / "candidate-shared.sh").exists())
            self.assertTrue((review_dir / "candidate-shared-env.sh").exists())
            self.assertTrue((review_dir / "candidate-shared-aliases.sh").exists())
            self.assertTrue((review_dir / "candidate-shared-functions.sh").exists())
            self.assertTrue((review_dir / "candidate-bash.sh").exists())
            self.assertTrue((review_dir / "candidate-zsh.sh").exists())
            self.assertTrue((review_dir / "shared-env.patch").exists())
            self.assertTrue((review_dir / "shared-aliases.patch").exists())
            self.assertTrue((review_dir / "shared-functions.patch").exists())
            self.assertTrue((review_dir / "bash-repo.patch").exists())
            self.assertTrue((review_dir / "zsh-repo.patch").exists())

            preview = json.loads((review_dir / "pull-preview.json").read_text(encoding="utf-8"))
            self.assertEqual(preview["proposed_shared_env_repo_path"], "config/shared/env.sh")
            self.assertEqual(preview["proposed_shared_aliases_repo_path"], "config/shared/aliases.sh")
            self.assertEqual(preview["proposed_shared_functions_repo_path"], "config/shared/functions.sh")
            self.assertEqual(preview["proposed_bash_repo_path"], "config/bash/interactive.sh")
            self.assertEqual(preview["proposed_zsh_repo_path"], "config/zsh/interactive.zsh")

            aliases_patch = (review_dir / "shared-aliases.patch").read_text(encoding="utf-8")
            self.assertIn("config/shared/aliases.sh", aliases_patch)
            self.assertIn("alias la=", aliases_patch)

    def test_apply_rejects_sync_pull_review_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias ll='ls -alF'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "apply",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(apply_result.returncode, 0)
            self.assertIn("sync-pull", apply_result.stderr)

    def test_sync_review_writes_decision_template(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias la='ls -A'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(review_result.returncode, 0, review_result.stderr)
            self.assertTrue((review_dir / "sync-review-summary.md").exists())
            self.assertTrue((review_dir / "decision-template.json").exists())
            decision_template = json.loads((review_dir / "decision-template.json").read_text(encoding="utf-8"))
            self.assertEqual(decision_template["kind"], "sync-review")
            self.assertTrue(any(entry["status"] == "pending-review" for entry in decision_template["entries"]))

    def test_sync_review_apply_approved_writes_repo_assets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias la='ls -A'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_path = review_dir / "decision-template.json"
            decision_template = json.loads(decision_path.read_text(encoding="utf-8"))
            for entry in decision_template["entries"]:
                if entry["status"] != "pending-review":
                    continue
                if entry["id"] == "shared-aliases":
                    entry["decision"] = "accept"
                else:
                    entry["decision"] = "reject"
            decision_path.write_text(json.dumps(decision_template, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                    "--apply-approved",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(apply_result.returncode, 0, apply_result.stderr)
            self.assertTrue((review_dir / "sync-review-apply-summary.md").exists())
            aliases_text = (repo_root / "config" / "shared" / "aliases.sh").read_text(encoding="utf-8")
            self.assertIn("alias la='ls -A'", aliases_text)

            refreshed_template = json.loads(decision_path.read_text(encoding="utf-8"))
            aliases_entry = next(entry for entry in refreshed_template["entries"] if entry["id"] == "shared-aliases")
            self.assertEqual(aliases_entry["status"], "already-present")

    def test_sync_review_apply_approved_requires_pending_decisions(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias la='ls -A'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                    "--apply-approved",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(apply_result.returncode, 0)
            self.assertIn("requires explicit decision", apply_result.stderr)

    def test_sync_review_apply_approved_supports_replace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias la='ls -A'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_path = review_dir / "decision-template.json"
            decision_template = json.loads(decision_path.read_text(encoding="utf-8"))
            for entry in decision_template["entries"]:
                if entry["id"] == "shared-aliases":
                    entry["decision"] = "replace"
                elif entry["status"] == "pending-review":
                    entry["decision"] = "reject"
            decision_path.write_text(json.dumps(decision_template, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                    "--apply-approved",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(apply_result.returncode, 0, apply_result.stderr)
            self.assertIn("replaced: 1", apply_result.stdout)
            aliases_text = (repo_root / "config" / "shared" / "aliases.sh").read_text(encoding="utf-8")
            self.assertEqual(aliases_text, "alias la='ls -A'\n")
            refreshed = json.loads(decision_path.read_text(encoding="utf-8"))
            aliases_entry = next(entry for entry in refreshed["entries"] if entry["id"] == "shared-aliases")
            self.assertEqual(aliases_entry["status"], "replaced-by-decision")

    def test_sync_review_apply_approved_supports_remove(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias ll='ls -alF'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_path = review_dir / "decision-template.json"
            decision_template = json.loads(decision_path.read_text(encoding="utf-8"))
            for entry in decision_template["entries"]:
                if entry["id"] == "shared-aliases":
                    entry["decision"] = "remove"
                elif entry["status"] == "pending-review":
                    entry["decision"] = "reject"
            decision_path.write_text(json.dumps(decision_template, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                    "--apply-approved",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(apply_result.returncode, 0, apply_result.stderr)
            self.assertIn("removed: 1", apply_result.stdout)
            aliases_text = (repo_root / "config" / "shared" / "aliases.sh").read_text(encoding="utf-8")
            self.assertNotIn("alias ll='ls -alF'", aliases_text)
            refreshed = json.loads(decision_path.read_text(encoding="utf-8"))
            aliases_entry = next(entry for entry in refreshed["entries"] if entry["id"] == "shared-aliases")
            self.assertEqual(aliases_entry["status"], "removed-by-decision")

    def test_sync_review_marks_conflict_for_different_alias_definition(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias ll='ls -lh'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)
            decision_template = json.loads((review_dir / "decision-template.json").read_text(encoding="utf-8"))
            aliases_entry = next(entry for entry in decision_template["entries"] if entry["id"] == "shared-aliases")
            self.assertEqual(aliases_entry["status"], "conflict")
            self.assertTrue(aliases_entry.get("conflict_reasons"))

    def test_sync_review_conflict_includes_line_context(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias ll='ls -lh'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_template = json.loads((review_dir / "decision-template.json").read_text(encoding="utf-8"))
            aliases_entry = next(entry for entry in decision_template["entries"] if entry["id"] == "shared-aliases")
            conflict_details = aliases_entry.get("conflict_details")
            self.assertIsInstance(conflict_details, list)
            alias_detail = next(detail for detail in conflict_details if detail["type"] == "alias" and detail["name"] == "ll")
            self.assertEqual(alias_detail["reason"], "alias 'll' differs from existing definition")
            self.assertEqual(alias_detail["candidate_start_line"], 1)
            self.assertEqual(alias_detail["candidate_end_line"], 1)
            self.assertEqual(alias_detail["existing_start_line"], 4)
            self.assertEqual(alias_detail["existing_end_line"], 4)
            self.assertEqual(alias_detail["candidate_snippet"], "alias ll='ls -lh'")
            self.assertEqual(alias_detail["existing_snippet"], "alias ll='ls -alF'")

    def test_sync_review_alias_comment_only_difference_is_not_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            aliases_path = repo_root / "config" / "shared" / "aliases.sh"
            aliases_path.write_text(
                "\n".join(
                    [
                        "# shellcheck shell=sh",
                        "alias bat='batcat'",
                        "alias fd='fdfind'",
                        "alias ll='ls -alF' # default",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias ll='ls -alF'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_template = json.loads((review_dir / "decision-template.json").read_text(encoding="utf-8"))
            aliases_entry = next(entry for entry in decision_template["entries"] if entry["id"] == "shared-aliases")
            self.assertEqual(aliases_entry["status"], "already-present")
            self.assertFalse(aliases_entry.get("conflict_reasons"))

    def test_sync_review_function_conflict_keeps_full_line_context_with_comment_brace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            functions_path = repo_root / "config" / "shared" / "functions.sh"
            functions_path.write_text(
                "\n".join(
                    [
                        "# shellcheck shell=sh",
                        "code() {",
                        '  command code-insiders "$@"',
                        "  # } brace in comment",
                        "}",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text(
                "\n".join(
                    [
                        "code() {",
                        '  command code "$@"',
                        "}",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_template = json.loads((review_dir / "decision-template.json").read_text(encoding="utf-8"))
            functions_entry = next(entry for entry in decision_template["entries"] if entry["id"] == "shared-functions")
            self.assertEqual(functions_entry["status"], "conflict")
            conflict_details = functions_entry.get("conflict_details")
            self.assertIsInstance(conflict_details, list)
            function_detail = next(
                detail for detail in conflict_details if detail["type"] == "function" and detail["name"] == "code"
            )
            self.assertEqual(function_detail["candidate_start_line"], 1)
            self.assertEqual(function_detail["candidate_end_line"], 3)
            self.assertEqual(function_detail["existing_start_line"], 2)
            self.assertEqual(function_detail["existing_end_line"], 5)
            self.assertIn("# } brace in comment", function_detail["existing_snippet"])
            self.assertTrue(function_detail["existing_snippet"].rstrip().endswith("}"))

    def test_sync_review_function_conflict_keeps_full_line_context_with_quoted_brace(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            functions_path = repo_root / "config" / "shared" / "functions.sh"
            functions_path.write_text(
                "\n".join(
                    [
                        "# shellcheck shell=sh",
                        "code() {",
                        '  echo "}"',
                        '  command code-insiders "$@"',
                        "}",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text(
                "\n".join(
                    [
                        "code() {",
                        '  command code "$@"',
                        "}",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_template = json.loads((review_dir / "decision-template.json").read_text(encoding="utf-8"))
            functions_entry = next(entry for entry in decision_template["entries"] if entry["id"] == "shared-functions")
            self.assertEqual(functions_entry["status"], "conflict")
            conflict_details = functions_entry.get("conflict_details")
            self.assertIsInstance(conflict_details, list)
            function_detail = next(
                detail for detail in conflict_details if detail["type"] == "function" and detail["name"] == "code"
            )
            self.assertEqual(function_detail["existing_start_line"], 2)
            self.assertEqual(function_detail["existing_end_line"], 5)
            self.assertIn('echo "}"', function_detail["existing_snippet"])
            self.assertIn('command code-insiders "$@"', function_detail["existing_snippet"])
            self.assertTrue(function_detail["existing_snippet"].rstrip().endswith("}"))

    def test_sync_review_remove_noop_does_not_report_removed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            aliases_path = repo_root / "config" / "shared" / "aliases.sh"
            aliases_path.write_text(
                "\n".join(
                    [
                        "# shellcheck shell=sh",
                        "alias bat='batcat'",
                        "alias fd='fdfind'",
                        "alias ll='ls -alF' # default",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias ll='ls -alF'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_path = review_dir / "decision-template.json"
            decision_template = json.loads(decision_path.read_text(encoding="utf-8"))
            for entry in decision_template["entries"]:
                if entry["id"] == "shared-aliases":
                    entry["decision"] = "remove"
            decision_path.write_text(json.dumps(decision_template, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                    "--apply-approved",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(apply_result.returncode, 0, apply_result.stderr)
            self.assertIn("removed: 0", apply_result.stdout)
            refreshed = json.loads(decision_path.read_text(encoding="utf-8"))
            aliases_entry = next(entry for entry in refreshed["entries"] if entry["id"] == "shared-aliases")
            self.assertEqual(aliases_entry["status"], "already-present")

    def test_sync_review_conflict_forbids_accept(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            repo_root = create_temp_repo_root(temp_root)
            bashrc = temp_root / ".bashrc"
            review_dir = temp_root / "pull-review"
            bashrc.write_text("alias ll='ls -lh'\n", encoding="utf-8")

            pull_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "pull",
                    "--profile",
                    "wsl-main",
                    "--bashrc-path",
                    str(bashrc),
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(pull_result.returncode, 0, pull_result.stderr)

            review_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(review_result.returncode, 0, review_result.stderr)

            decision_path = review_dir / "decision-template.json"
            decision_template = json.loads(decision_path.read_text(encoding="utf-8"))
            for entry in decision_template["entries"]:
                if entry["id"] == "shared-aliases":
                    entry["decision"] = "accept"
                elif entry["status"] == "pending-review":
                    entry["decision"] = "reject"
            decision_path.write_text(json.dumps(decision_template, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "--repo-root",
                    str(repo_root),
                    "sync",
                    "review",
                    "--review-dir",
                    str(review_dir),
                    "--apply-approved",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(apply_result.returncode, 0)
            self.assertIn("use replace/remove/reject/defer", apply_result.stderr)


if __name__ == "__main__":
    unittest.main()
