from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InitScanResult:
    shared_candidates: tuple[str, ...]
    bash_candidates: tuple[str, ...]
    zsh_candidates: tuple[str, ...]


def scan_init_candidates(bashrc_path: Path | None, zshrc_path: Path | None) -> InitScanResult:
    bash_text = _read_text(bashrc_path)
    zsh_text = _read_text(zshrc_path)

    shared = []
    bash_only = []
    zsh_only = []

    if bash_text:
        shared.extend(_extract_shared_candidates(bash_text))
        bash_only.extend(_extract_bash_candidates(bash_text))
    if zsh_text:
        shared.extend(_extract_shared_candidates(zsh_text))
        zsh_only.extend(_extract_zsh_candidates(zsh_text))

    return InitScanResult(
        shared_candidates=_dedupe(shared),
        bash_candidates=_dedupe(bash_only),
        zsh_candidates=_dedupe(zsh_only),
    )


def _read_text(path: Path | None) -> str:
    if path is None or not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _extract_shared_candidates(text: str) -> list[str]:
    candidates: list[str] = []
    shell_common_block = _extract_guarded_block(text, ".shell_common")
    if shell_common_block is not None:
        candidates.append(shell_common_block)

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith('alias ll=') or stripped.startswith('alias la=') or stripped.startswith('alias l='):
            candidates.append(stripped)
        elif stripped.startswith("alias bat=") or stripped.startswith("alias fd="):
            candidates.append(stripped)

    block = _extract_function_block(text, "code()")
    if block is not None:
        candidates.append(block)

    return candidates


def _extract_bash_candidates(text: str) -> list[str]:
    patterns = (
        ".bashrc.d",
        "fnm env --shell bash",
        "atuin init bash",
        "blesh/ble.sh",
    )
    return _extract_matching_lines(text, patterns)


def _extract_zsh_candidates(text: str) -> list[str]:
    patterns = (
        "autoload -Uz compinit",
        "compinit",
        "key-bindings.zsh",
        "completion.zsh",
        "direnv hook zsh",
        "fnm env --shell zsh",
        "atuin init zsh",
        "powerlevel10k.zsh-theme",
        ".p10k.zsh",
    )
    return _extract_matching_lines(text, patterns)


def _extract_matching_lines(text: str, patterns: tuple[str, ...]) -> list[str]:
    matches: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and any(pattern in stripped for pattern in patterns):
            matches.append(stripped)
    return matches


def _extract_function_block(text: str, function_prefix: str) -> str | None:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip().startswith(f"{function_prefix} {{"):
            block = [line.rstrip()]
            depth = line.count("{") - line.count("}")
            for follow in lines[index + 1 :]:
                block.append(follow.rstrip())
                depth += follow.count("{") - follow.count("}")
                if depth <= 0:
                    break
            return "\n".join(block).strip()
    return None


def _extract_guarded_block(text: str, needle: str) -> str | None:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if needle not in line:
            continue

        start = index
        while start >= 0:
            if lines[start].strip().startswith("if "):
                break
            if start == 0:
                start = index
                break
            start -= 1

        if lines[start].strip().startswith("if "):
            end = index
            while end < len(lines):
                if lines[end].strip() == "fi":
                    return "\n".join(line.rstrip() for line in lines[start : end + 1]).strip()
                end += 1

        return lines[index].strip()

    return None


def _dedupe(values: list[str]) -> tuple[str, ...]:
    deduped: list[str] = []
    for value in values:
        if value not in deduped:
            deduped.append(value)
    return tuple(deduped)
