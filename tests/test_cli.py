from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]


class CLITest(unittest.TestCase):
    def test_help_includes_main_commands(self) -> None:
        result = subprocess.run(
            ["/bin/bash", str(REPO_ROOT / "scripts" / "setup"), "--help"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("init", "sync", "status", "apply", "rollback"):
            self.assertIn(name, result.stdout)

    def test_status_resolves_default_profile(self) -> None:
        result = subprocess.run(
            ["/bin/bash", str(REPO_ROOT / "scripts" / "setup"), "status"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("profile: wsl-main", result.stdout)
        self.assertIn("capabilities: shell-core", result.stdout)

    def test_sync_push_writes_plan_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            plan_path = temp_root / "push-plan.json"
            target_path = temp_root / ".bashrc"
            backup_root = temp_root / "backup"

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
                    "--plan-out",
                    str(plan_path),
                    "--plan-id",
                    "push-plan-001",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("generated plan:", result.stdout)
            self.assertTrue(plan_path.exists())
            payload = json.loads(plan_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["plan_id"], "push-plan-001")
            self.assertEqual(payload["shell"], "bash")
            self.assertEqual(payload["managed_source"], "~/.config/shell-setup-kit/bash/main.sh")

    def test_sync_push_review_dir_writes_summary_and_plan(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            review_dir = temp_root / "review"
            target_path = temp_root / ".zshrc"
            backup_root = temp_root / "backup"

            result = subprocess.run(
                [
                    "/bin/bash",
                    str(REPO_ROOT / "scripts" / "setup"),
                    "sync",
                    "push",
                    "--profile",
                    "wsl-main",
                    "--shell",
                    "zsh",
                    "--target-path",
                    str(target_path),
                    "--backup-root",
                    str(backup_root),
                    "--review-dir",
                    str(review_dir),
                    "--plan-id",
                    "push-review-001",
                ],
                cwd=REPO_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("review dir:", result.stdout)
            self.assertTrue((review_dir / "summary.md").exists())
            self.assertTrue((review_dir / "managed-block-plan.json").exists())

    def test_init_writes_review_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            bashrc = temp_root / ".bashrc"
            zshrc = temp_root / ".zshrc"
            review_dir = temp_root / "init-review"
            bashrc.write_text('alias ll="ls -alF"\n', encoding="utf-8")
            zshrc.write_text('autoload -Uz compinit\ncompinit\n', encoding="utf-8")

            result = subprocess.run(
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

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("generated init review:", result.stdout)
            self.assertTrue((review_dir / "summary.md").exists())
            self.assertTrue((review_dir / "bashrc.diff").exists())
            self.assertTrue((review_dir / "zshrc.diff").exists())
            self.assertTrue((review_dir / "bashrc.preview").exists())
            self.assertTrue((review_dir / "zshrc.preview").exists())
            self.assertTrue((review_dir / "init-preview.json").exists())
            self.assertTrue((review_dir / "bash-managed-block-plan.json").exists())
            self.assertTrue((review_dir / "zsh-managed-block-plan.json").exists())


if __name__ == "__main__":
    unittest.main()
