from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class ShellManifest:
    name: str
    entry_file: str
    managed_source: str


@dataclass(frozen=True)
class CapabilityManifest:
    name: str
    packages: tuple[str, ...]
    tools: tuple[str, ...]
    shared_fragments: tuple[str, ...]
    bash_fragments: tuple[str, ...]
    zsh_fragments: tuple[str, ...]
    plugins: tuple[str, ...]


@dataclass(frozen=True)
class ProfileManifest:
    name: str
    shells: tuple[str, ...]
    capabilities: tuple[str, ...]
    host_kind: str
    host_distro: str


def load_toml(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def _require_string(data: dict, key: str, path: Path) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{path}: missing or invalid string field '{key}'")
    return value


def _require_string_list(data: dict, key: str, path: Path) -> tuple[str, ...]:
    value = data.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ValueError(f"{path}: missing or invalid string list field '{key}'")
    return tuple(value)


def _optional_string_list(data: dict, key: str, path: Path) -> tuple[str, ...]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ValueError(f"{path}: invalid string list field '{key}'")
    return tuple(value)


def load_shell_manifest(path: Path) -> ShellManifest:
    data = load_toml(path)
    return ShellManifest(
        name=_require_string(data, "name", path),
        entry_file=_require_string(data, "entry_file", path),
        managed_source=_require_string(data, "managed_source", path),
    )


def load_capability_manifest(path: Path) -> CapabilityManifest:
    data = load_toml(path)
    fragments = data.get("fragments", {})
    if not isinstance(fragments, dict):
        raise ValueError(f"{path}: invalid table 'fragments'")

    return CapabilityManifest(
        name=_require_string(data, "name", path),
        packages=_optional_string_list(data, "packages", path),
        tools=_optional_string_list(data, "tools", path),
        shared_fragments=_optional_string_list(fragments, "shared", path),
        bash_fragments=_optional_string_list(fragments, "bash", path),
        zsh_fragments=_optional_string_list(fragments, "zsh", path),
        plugins=_optional_string_list(data, "plugins", path),
    )


def load_profile_manifest(path: Path) -> ProfileManifest:
    data = load_toml(path)
    host = data.get("host", {})
    if not isinstance(host, dict):
        raise ValueError(f"{path}: invalid table 'host'")

    return ProfileManifest(
        name=_require_string(data, "name", path),
        shells=_require_string_list(data, "shells", path),
        capabilities=_require_string_list(data, "capabilities", path),
        host_kind=_require_string(host, "kind", path),
        host_distro=_require_string(host, "distro", path),
    )
