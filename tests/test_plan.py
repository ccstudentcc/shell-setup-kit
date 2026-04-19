from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shell_setup_kit.plan import (  # noqa: E402
    ManagedBlockPlan,
    build_managed_block_plan,
    read_managed_block_plan,
    template_path_for_shell,
    write_managed_block_plan,
)


class PlanTest(unittest.TestCase):
    def test_plan_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            plan_path = Path(temp_dir) / "plan.json"
            expected = ManagedBlockPlan(
                plan_id="plan-001",
                shell="bash",
                target_path="/tmp/.bashrc",
                managed_source="~/.config/shell-setup-kit/bash/main.sh",
                backup_root="/tmp/backup",
            )

            write_managed_block_plan(plan_path, expected)
            actual = read_managed_block_plan(plan_path)

        self.assertEqual(actual, expected)

    def test_template_path_for_shell(self) -> None:
        bash_template = template_path_for_shell(REPO_ROOT, "bash")
        zsh_template = template_path_for_shell(REPO_ROOT, "zsh")

        self.assertEqual(bash_template, REPO_ROOT / "runtime" / "templates" / "bashrc.managed.sh")
        self.assertEqual(zsh_template, REPO_ROOT / "runtime" / "templates" / "zshrc.managed.sh")

    def test_build_managed_block_plan_uses_profile_shell_manifest(self) -> None:
        plan = build_managed_block_plan(
            REPO_ROOT,
            profile_name="wsl-main",
            shell_name="zsh",
            target_path="/tmp/.zshrc",
            backup_root="/tmp/backup",
            plan_id="plan-zsh-001",
        )

        self.assertEqual(plan.plan_id, "plan-zsh-001")
        self.assertEqual(plan.shell, "zsh")
        self.assertEqual(plan.target_path, "/tmp/.zshrc")
        self.assertEqual(plan.managed_source, "~/.config/shell-setup-kit/zsh/main.zsh")


if __name__ == "__main__":
    unittest.main()
