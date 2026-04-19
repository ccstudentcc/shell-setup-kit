from __future__ import annotations

from pathlib import Path
import shutil


BEGIN_MARK = "# >>> shell-setup-kit >>>"
END_MARK = "# <<< shell-setup-kit <<<"


def render_managed_block(template_path: Path, *, managed_source: str) -> str:
    template = template_path.read_text(encoding="utf-8")
    return template.replace("{{managed_source}}", managed_source).rstrip("\n")


def replace_marked_block(
    existing_text: str,
    managed_content: str,
    *,
    begin_mark: str = BEGIN_MARK,
    end_mark: str = END_MARK,
) -> str:
    managed_block = f"{begin_mark}\n{managed_content}\n{end_mark}"
    lines = existing_text.splitlines()

    start_index = None
    end_index = None
    for index, line in enumerate(lines):
        if line == begin_mark and start_index is None:
            start_index = index
        elif line == end_mark and start_index is not None:
            end_index = index
            break

    if start_index is not None and end_index is not None:
        new_lines = lines[:start_index] + managed_block.splitlines() + lines[end_index + 1 :]
    else:
        new_lines = lines[:]
        if new_lines and new_lines[-1] != "":
            new_lines.append("")
        new_lines.extend(managed_block.splitlines())

    return "\n".join(new_lines).rstrip("\n") + "\n"


def backup_existing_path(target_path: Path, backup_root: Path) -> Path | None:
    if not target_path.exists():
        return None

    backup_root.mkdir(parents=True, exist_ok=True)
    encoded_name = str(target_path).replace("/", "__").lstrip("_")
    backup_path = backup_root / encoded_name
    shutil.copy2(target_path, backup_path)
    return backup_path


def apply_managed_block(
    target_path: Path,
    managed_content: str,
    *,
    backup_root: Path,
    begin_mark: str = BEGIN_MARK,
    end_mark: str = END_MARK,
) -> Path | None:
    backup_path = backup_existing_path(target_path, backup_root)
    existing_text = target_path.read_text(encoding="utf-8") if target_path.exists() else ""
    updated_text = replace_marked_block(
        existing_text,
        managed_content,
        begin_mark=begin_mark,
        end_mark=end_mark,
    )
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(updated_text, encoding="utf-8")
    return backup_path
