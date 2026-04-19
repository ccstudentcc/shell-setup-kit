from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .manifest import (
    CapabilityManifest,
    ProfileManifest,
    ShellManifest,
    load_capability_manifest,
    load_profile_manifest,
    load_shell_manifest,
)


@dataclass(frozen=True)
class LoadedProfile:
    profile: ProfileManifest
    capabilities: tuple[CapabilityManifest, ...]
    shells: tuple[ShellManifest, ...]


def load_profile_bundle(repo_root: Path, profile_name: str) -> LoadedProfile:
    profile_path = repo_root / "manifests" / "profiles" / f"{profile_name}.toml"
    profile = load_profile_manifest(profile_path)

    capability_manifests = tuple(
        load_capability_manifest(repo_root / "manifests" / "capabilities" / f"{capability}.toml")
        for capability in profile.capabilities
    )
    shell_manifests = tuple(
        load_shell_manifest(repo_root / "manifests" / "shells" / f"{shell_name}.toml")
        for shell_name in profile.shells
    )

    return LoadedProfile(profile=profile, capabilities=capability_manifests, shells=shell_manifests)
