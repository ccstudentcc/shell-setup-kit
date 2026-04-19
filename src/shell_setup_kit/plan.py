from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

from .profiles import load_profile_bundle


@dataclass(frozen=True)
class ManagedBlockPlan:
    plan_id: str
    shell: str
    target_path: str
    managed_source: str
    backup_root: str
    begin_mark: str = "# >>> shell-setup-kit >>>"
    end_mark: str = "# <<< shell-setup-kit <<<"


def write_managed_block_plan(path: Path, plan: ManagedBlockPlan) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(plan), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def read_managed_block_plan(path: Path) -> ManagedBlockPlan:
    data = json.loads(path.read_text(encoding="utf-8"))
    shell = _require_string(data, "shell", path)
    if shell not in {"bash", "zsh"}:
        raise ValueError(f"{path}: unsupported shell '{shell}'")

    return ManagedBlockPlan(
        plan_id=_require_string(data, "plan_id", path),
        shell=shell,
        target_path=_require_string(data, "target_path", path),
        managed_source=_require_string(data, "managed_source", path),
        backup_root=_require_string(data, "backup_root", path),
        begin_mark=_require_string(data, "begin_mark", path),
        end_mark=_require_string(data, "end_mark", path),
    )


def template_path_for_shell(repo_root: Path, shell: str) -> Path:
    if shell == "bash":
        return repo_root / "runtime" / "templates" / "bashrc.managed.sh"
    if shell == "zsh":
        return repo_root / "runtime" / "templates" / "zshrc.managed.sh"
    raise ValueError(f"unsupported shell '{shell}'")


def build_managed_block_plan(
    repo_root: Path,
    *,
    profile_name: str,
    shell_name: str,
    target_path: str,
    backup_root: str,
    plan_id: str,
) -> ManagedBlockPlan:
    loaded = load_profile_bundle(repo_root, profile_name)

    shell_manifest = next((shell for shell in loaded.shells if shell.name == shell_name), None)
    if shell_manifest is None:
        raise ValueError(f"profile '{profile_name}' does not enable shell '{shell_name}'")

    return ManagedBlockPlan(
        plan_id=plan_id,
        shell=shell_manifest.name,
        target_path=target_path,
        managed_source=shell_manifest.managed_source,
        backup_root=backup_root,
    )


def _require_string(data: dict, key: str, path: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{path}: missing or invalid string field '{key}'")
    return value
