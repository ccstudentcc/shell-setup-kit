from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shell_setup_kit.plan import ManagedBlockPlan  # noqa: E402
from shell_setup_kit.review import (  # noqa: E402
    read_review_metadata,
    write_init_review_artifacts,
    write_pull_review_artifacts,
    write_push_review_artifacts,
    write_sync_review_artifacts,
)


class ReviewTest(unittest.TestCase):
    def test_write_push_review_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            review_dir = Path(temp_dir) / "review"
            plan = ManagedBlockPlan(
                plan_id="review-001",
                shell="bash",
                target_path="/tmp/.bashrc",
                managed_source="~/.config/shell-setup-kit/bash/main.sh",
                backup_root="/tmp/backup",
            )

            plan_path = write_push_review_artifacts(
                review_dir,
                profile_name="wsl-main",
                plan=plan,
            )

            self.assertEqual(plan_path, review_dir / "managed-block-plan.json")
            self.assertTrue(plan_path.exists())
            summary = (review_dir / "summary.md").read_text(encoding="utf-8")
            self.assertIn("wsl-main", summary)
            self.assertIn("review-001", summary)
            metadata = read_review_metadata(review_dir / "review-metadata.json")
            self.assertEqual(metadata.kind, "sync-push")
            self.assertEqual(metadata.plan_file, "managed-block-plan.json")
            self.assertIsNone(metadata.details_file)

    def test_write_init_review_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            review_dir = Path(temp_dir) / "review"
            write_init_review_artifacts(
                review_dir,
                profile_name="wsl-main",
                bashrc_path=Path("/tmp/.bashrc"),
                zshrc_path=Path("/tmp/.zshrc"),
                bash_before="before bash\n",
                bash_after="after bash\n",
                zsh_before="before zsh\n",
                zsh_after="after zsh\n",
                shared_candidates=("alias ll='ls -alF'",),
                bash_candidates=('eval "$(fnm env --shell bash)"',),
                zsh_candidates=('eval "$(atuin init zsh)"',),
                bash_plan=ManagedBlockPlan(
                    plan_id="init-bash-001",
                    shell="bash",
                    target_path="/tmp/.bashrc",
                    managed_source="~/.config/shell-setup-kit/bash/main.sh",
                    backup_root="/tmp/review-backup",
                ),
                zsh_plan=ManagedBlockPlan(
                    plan_id="init-zsh-001",
                    shell="zsh",
                    target_path="/tmp/.zshrc",
                    managed_source="~/.config/shell-setup-kit/zsh/main.zsh",
                    backup_root="/tmp/review-backup",
                ),
            )

            self.assertTrue((review_dir / "summary.md").exists())
            self.assertTrue((review_dir / "candidate-shared.sh").exists())
            self.assertTrue((review_dir / "candidate-bash.sh").exists())
            self.assertTrue((review_dir / "candidate-zsh.sh").exists())
            self.assertTrue((review_dir / "bashrc.diff").exists())
            self.assertTrue((review_dir / "zshrc.diff").exists())
            self.assertTrue((review_dir / "bashrc.preview").exists())
            self.assertTrue((review_dir / "zshrc.preview").exists())
            self.assertTrue((review_dir / "init-preview.json").exists())
            self.assertTrue((review_dir / "bash-managed-block-plan.json").exists())
            self.assertTrue((review_dir / "zsh-managed-block-plan.json").exists())
            metadata = read_review_metadata(review_dir / "review-metadata.json")
            self.assertEqual(metadata.kind, "init")
            self.assertIsNone(metadata.plan_file)
            self.assertEqual(metadata.details_file, "init-preview.json")

    def test_write_pull_review_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            review_dir = Path(temp_dir) / "review"
            write_pull_review_artifacts(
                review_dir,
                repo_root=REPO_ROOT,
                profile_name="wsl-main",
                bashrc_path=Path("/tmp/.bashrc"),
                zshrc_path=Path("/tmp/.zshrc"),
                shared_env_repo_path="config/shared/env.sh",
                shared_aliases_repo_path="config/shared/aliases.sh",
                shared_functions_repo_path="config/shared/functions.sh",
                bash_repo_path="config/bash/interactive.sh",
                zsh_repo_path="config/zsh/interactive.zsh",
                shared_candidates=("alias ll='ls -alF'",),
                bash_candidates=('eval "$(fnm env --shell bash)"',),
                zsh_candidates=('eval "$(atuin init zsh)"',),
            )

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
            metadata = read_review_metadata(review_dir / "review-metadata.json")
            self.assertEqual(metadata.kind, "sync-pull")
            self.assertIsNone(metadata.plan_file)
            self.assertEqual(metadata.details_file, "pull-preview.json")

    def test_write_sync_review_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            review_dir = Path(temp_dir) / "review"
            write_pull_review_artifacts(
                review_dir,
                repo_root=REPO_ROOT,
                profile_name="wsl-main",
                bashrc_path=Path("/tmp/.bashrc"),
                zshrc_path=Path("/tmp/.zshrc"),
                shared_env_repo_path="config/shared/env.sh",
                shared_aliases_repo_path="config/shared/aliases.sh",
                shared_functions_repo_path="config/shared/functions.sh",
                bash_repo_path="config/bash/interactive.sh",
                zsh_repo_path="config/zsh/interactive.zsh",
                shared_candidates=("alias la='ls -A'",),
                bash_candidates=(),
                zsh_candidates=(),
            )

            write_sync_review_artifacts(review_dir, repo_root=REPO_ROOT)

            self.assertTrue((review_dir / "sync-review-summary.md").exists())
            self.assertTrue((review_dir / "decision-template.json").exists())


if __name__ == "__main__":
    unittest.main()
