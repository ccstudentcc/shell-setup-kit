from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shell_setup_kit.detect import detect_host  # noqa: E402


class DetectTest(unittest.TestCase):
    def test_detect_wsl_from_env_and_os_release(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            proc_version = Path(temp_dir) / "proc_version"
            os_release = Path(temp_dir) / "os-release"
            proc_version.write_text("Linux version test\n", encoding="utf-8")
            os_release.write_text('ID="ubuntu"\n', encoding="utf-8")

            host = detect_host(
                environ={"WSL_INTEROP": "/run/WSL/1", "HOME": temp_dir},
                proc_version_path=proc_version,
                os_release_path=os_release,
            )

        self.assertEqual(host.kind, "wsl")
        self.assertEqual(host.distro, "ubuntu")

    def test_detect_linux_without_wsl_markers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            proc_version = Path(temp_dir) / "proc_version"
            os_release = Path(temp_dir) / "os-release"
            proc_version.write_text("Linux version test\n", encoding="utf-8")
            os_release.write_text("ID=debian\n", encoding="utf-8")

            host = detect_host(
                environ={"HOME": temp_dir},
                proc_version_path=proc_version,
                os_release_path=os_release,
            )

        self.assertEqual(host.kind, "linux")
        self.assertEqual(host.distro, "debian")


if __name__ == "__main__":
    unittest.main()
