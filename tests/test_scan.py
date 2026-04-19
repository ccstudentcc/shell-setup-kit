from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from shell_setup_kit.scan import scan_init_candidates  # noqa: E402


class ScanTest(unittest.TestCase):
    def test_scan_init_candidates_detects_known_patterns(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            bashrc = temp_root / ".bashrc"
            zshrc = temp_root / ".zshrc"
            bashrc.write_text(
                "\n".join(
                    [
                        'if [ -f "$HOME/.shell_common" ]; then',
                        '  . "$HOME/.shell_common"',
                        "fi",
                        "alias ll='ls -alF'",
                        'if command -v fnm >/dev/null 2>&1; then eval "$(fnm env --shell bash)"; fi',
                        'eval "$(atuin init bash)"',
                        '[ -d "$HOME/.bashrc.d" ] && . "$HOME/.bashrc.d/10-fzf.sh"',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            zshrc.write_text(
                "\n".join(
                    [
                        "autoload -Uz compinit",
                        "compinit",
                        '[ -f /usr/share/doc/fzf/examples/key-bindings.zsh ] && . /usr/share/doc/fzf/examples/key-bindings.zsh',
                        'command -v direnv >/dev/null 2>&1 && eval "$(direnv hook zsh)"',
                        'eval "$(atuin init zsh)"',
                        'source "$HOME/.p10k.zsh"',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            result = scan_init_candidates(bashrc, zshrc)

        self.assertTrue(any(".shell_common" in line for line in result.shared_candidates))
        self.assertTrue(any("alias ll=" in line for line in result.shared_candidates))
        self.assertTrue(any("fnm env --shell bash" in line for line in result.bash_candidates))
        self.assertTrue(any("compinit" in line for line in result.zsh_candidates))
        self.assertTrue(any(".p10k.zsh" in line for line in result.zsh_candidates))


if __name__ == "__main__":
    unittest.main()
