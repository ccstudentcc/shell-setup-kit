from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shell_setup_kit.manifest import load_profile_manifest  # noqa: E402
from shell_setup_kit.profiles import load_profile_bundle  # noqa: E402


class ManifestTest(unittest.TestCase):
    def test_load_profile_bundle(self) -> None:
        loaded = load_profile_bundle(REPO_ROOT, "wsl-main")

        self.assertEqual(loaded.profile.name, "wsl-main")
        self.assertEqual(tuple(shell.name for shell in loaded.shells), ("bash", "zsh"))
        self.assertEqual(tuple(capability.name for capability in loaded.capabilities), ("shell-core",))
        self.assertEqual(loaded.profile.host_kind, "wsl")
        self.assertEqual(loaded.profile.host_distro, "ubuntu")

    def test_missing_required_profile_field_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "broken.toml"
            manifest_path.write_text(
                'name = "broken"\n'
                'shells = ["bash"]\n'
                "[host]\n"
                'kind = "wsl"\n'
                'distro = "ubuntu"\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "capabilities"):
                load_profile_manifest(manifest_path)


if __name__ == "__main__":
    unittest.main()
