from __future__ import annotations

from pathlib import Path
import sys
import subprocess
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shell_setup_kit.apply import (  # noqa: E402
    BEGIN_MARK,
    END_MARK,
    apply_managed_block,
    render_managed_block,
    replace_marked_block,
)
from shell_setup_kit.plan import ManagedBlockPlan, write_managed_block_plan  # noqa: E402


class ApplyTest(unittest.TestCase):
    def test_render_managed_block(self) -> None:
        template_path = REPO_ROOT / "runtime" / "templates" / "bashrc.managed.sh"

        rendered = render_managed_block(
            template_path,
            managed_source="~/.config/shell-setup-kit/bash/main.sh",
        )

        self.assertIn('~/.config/shell-setup-kit/bash/main.sh', rendered)
        self.assertNotIn("{{managed_source}}", rendered)

    def test_replace_marked_block_updates_only_managed_section(self) -> None:
        existing = (
            "line-before\n"
            f"{BEGIN_MARK}\n"
            "old managed line\n"
            f"{END_MARK}\n"
            "line-after\n"
        )

        updated = replace_marked_block(existing, "new managed line")

        self.assertIn("line-before", updated)
        self.assertIn("new managed line", updated)
        self.assertIn("line-after", updated)
        self.assertNotIn("old managed line", updated)

    def test_apply_managed_block_writes_backup_and_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            target_path = temp_root / ".bashrc"
            backup_root = temp_root / "backup"
            target_path.write_text("original line\n", encoding="utf-8")

            backup_path = apply_managed_block(
                target_path,
                "managed line",
                backup_root=backup_root,
            )

            self.assertIsNotNone(backup_path)
            self.assertEqual(backup_path.read_text(encoding="utf-8"), "original line\n")
            self.assertIn("managed line", target_path.read_text(encoding="utf-8"))

    def test_cli_apply_uses_plan_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            target_path = temp_root / ".bashrc"
            backup_root = temp_root / "backup"
            plan_path = temp_root / "plan.json"
            target_path.write_text("before\n", encoding="utf-8")

            write_managed_block_plan(
                plan_path,
                ManagedBlockPlan(
                    plan_id="plan-apply-001",
                    shell="bash",
                    target_path=str(target_path),
                    managed_source="~/.config/shell-setup-kit/bash/main.sh",
                    backup_root=str(backup_root),
                ),
            )

            result = subprocess.run(
                ["/bin/bash", str(REPO_ROOT / "scripts" / "setup"), "apply", "--plan", str(plan_path)],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("applied plan: plan-apply-001", result.stdout)
            self.assertIn(BEGIN_MARK, target_path.read_text(encoding="utf-8"))

    def test_cli_apply_uses_review_dir(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            review_dir = temp_root / "review"
            target_path = temp_root / ".bashrc"
            backup_root = temp_root / "backup"
            target_path.write_text("before\n", encoding="utf-8")

            result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "sync",
                    "push",
                    "--profile",
                    "wsl-main",
                    "--shell",
                    "bash",
                    "--target-path",
                    str(target_path),
                    "--backup-root",
                    str(backup_root),
                    "--review-dir",
                    str(review_dir),
                    "--plan-id",
                    "review-apply-001",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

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

            self.assertEqual(apply_result.returncode, 0, apply_result.stderr)
            self.assertIn("applied plan: review-apply-001", apply_result.stdout)
            self.assertIn(BEGIN_MARK, target_path.read_text(encoding="utf-8"))

    def test_cli_apply_init_review_dir_requires_explicit_shell(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            bashrc = temp_root / ".bashrc"
            zshrc = temp_root / ".zshrc"
            review_dir = temp_root / "init-review"
            bashrc.write_text('alias ll="ls -alF"\n', encoding="utf-8")
            zshrc.write_text('autoload -Uz compinit\ncompinit\n', encoding="utf-8")

            init_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "init",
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
            self.assertEqual(init_result.returncode, 0, init_result.stderr)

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
            self.assertIn("requires --shell", apply_result.stderr)

    def test_cli_apply_init_review_dir_uses_selected_shell_plan(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            bashrc = temp_root / ".bashrc"
            zshrc = temp_root / ".zshrc"
            review_dir = temp_root / "init-review"
            bashrc.write_text('alias ll="ls -alF"\n', encoding="utf-8")
            zshrc.write_text('autoload -Uz compinit\ncompinit\n', encoding="utf-8")

            init_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "init",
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
            self.assertEqual(init_result.returncode, 0, init_result.stderr)

            apply_result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "apply",
                    "--review-dir",
                    str(review_dir),
                    "--shell",
                    "bash",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(apply_result.returncode, 0, apply_result.stderr)
            self.assertIn("applied plan: init-bash-", apply_result.stdout)
            bash_text = bashrc.read_text(encoding="utf-8")
            zsh_text = zshrc.read_text(encoding="utf-8")
            self.assertIn(BEGIN_MARK, bash_text)
            self.assertNotIn(BEGIN_MARK, zsh_text)


if __name__ == "__main__":
    unittest.main()
