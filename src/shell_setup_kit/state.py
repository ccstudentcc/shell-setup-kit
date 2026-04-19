from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
import os


TOOLKIT_NAME = "shell-setup-kit"
APPLIED_STATE_FILE = "applied-state.json"


@dataclass(frozen=True)
class AppliedState:
    profile: str
    capabilities: tuple[str, ...]
    plan_id: str


def default_state_dir(environ: dict[str, str] | None = None) -> Path:
    env = os.environ if environ is None else environ
    state_home = env.get("XDG_STATE_HOME")
    if state_home:
        return Path(state_home) / TOOLKIT_NAME
    return Path(env.get("HOME", "~")).expanduser() / ".local" / "state" / TOOLKIT_NAME


def write_applied_state(path: Path, state: AppliedState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(state)
    payload["capabilities"] = list(state.capabilities)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_applied_state(path: Path) -> AppliedState | None:
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return AppliedState(
        profile=_require_string(data, "profile", path),
        capabilities=tuple(_require_string_list(data, "capabilities", path)),
        plan_id=_require_string(data, "plan_id", path),
    )


def default_applied_state_path(environ: dict[str, str] | None = None) -> Path:
    return default_state_dir(environ) / APPLIED_STATE_FILE


def _require_string(data: dict, key: str, path: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path}: missing or invalid string field '{key}'")
    return value


def _require_string_list(data: dict, key: str, path: Path) -> list[str]:
    value = data.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ValueError(f"{path}: missing or invalid string list field '{key}'")
    return value
