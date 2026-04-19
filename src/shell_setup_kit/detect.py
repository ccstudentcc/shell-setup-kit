from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class HostInfo:
    kind: str
    distro: str


def detect_host(
    *,
    environ: dict[str, str] | None = None,
    proc_version_path: Path | None = None,
    os_release_path: Path | None = None,
) -> HostInfo:
    env = os.environ if environ is None else environ
    proc_version_path = Path("/proc/version") if proc_version_path is None else proc_version_path
    os_release_path = Path("/etc/os-release") if os_release_path is None else os_release_path

    kind = "wsl" if _is_wsl(env, proc_version_path) else "linux"
    distro = _read_os_release_id(os_release_path)
    return HostInfo(kind=kind, distro=distro)


def _is_wsl(environ: dict[str, str], proc_version_path: Path) -> bool:
    if environ.get("WSL_INTEROP") or environ.get("WSL_DISTRO_NAME"):
        return True
    if not proc_version_path.exists():
        return False
    return "microsoft" in proc_version_path.read_text(encoding="utf-8").lower()


def _read_os_release_id(path: Path) -> str:
    if not path.exists():
        return "unknown"

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("ID="):
            return line.split("=", 1)[1].strip().strip('"') or "unknown"
    return "unknown"
