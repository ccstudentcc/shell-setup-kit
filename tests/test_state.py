from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shell_setup_kit.state import (  # noqa: E402
    AppliedState,
    default_applied_state_path,
    default_state_dir,
    read_applied_state,
    write_applied_state,
)


class StateTest(unittest.TestCase):
    def test_default_state_dir_prefers_xdg(self) -> None:
        state_dir = default_state_dir({"XDG_STATE_HOME": "/tmp/xdg-state", "HOME": "/tmp/home"})
        self.assertEqual(state_dir, Path("/tmp/xdg-state/shell-setup-kit"))

    def test_default_applied_state_path_uses_home(self) -> None:
        state_path = default_applied_state_path({"HOME": "/tmp/home"})
        self.assertEqual(state_path, Path("/tmp/home/.local/state/shell-setup-kit/applied-state.json"))

    def test_read_write_applied_state_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "applied-state.json"
            expected = AppliedState(
                profile="wsl-main",
                capabilities=("shell-core",),
                plan_id="plan-001",
            )

            write_applied_state(state_path, expected)
            actual = read_applied_state(state_path)

        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
