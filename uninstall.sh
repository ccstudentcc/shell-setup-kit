#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

is_true() {
  case "${1:-}" in
    1|true|TRUE|yes|YES|y|Y) return 0 ;;
    *) return 1 ;;
  esac
}

remove_bashrc_d() {
  rm -f "$HOME/.bashrc.d/10-fzf.sh"
  rm -f "$HOME/.bashrc.d/20-direnv.sh"
  rm -f "$HOME/.bashrc.d/30-ble.sh.sh"
  rm -f "$HOME/.bashrc.d/40-atuin.sh"
}

remove_ble() {
  rm -rf "$HOME/.local/share/blesh"
}

remove_atuin() {
  rm -rf "$HOME/.atuin"
}

remove_uv() {
  rm -f "$HOME/.config/uv/uv.toml"
}

main() {
  if ! is_true "${SKIP_BASHRC_D:-}"; then
    remove_bashrc_d
  fi

  if ! is_true "${SKIP_BLE_REMOVE:-}"; then
    remove_ble
  fi

  if ! is_true "${SKIP_ATUIN_REMOVE:-}"; then
    remove_atuin
  fi

  if ! is_true "${SKIP_UV_REMOVE:-}"; then
    remove_uv
  fi

  echo "Done."
  echo "Note: ~/.bashrc was not modified. Remove the appended snippet manually if needed."
  echo "Reference snippet path: $REPO_ROOT/bashrc.append.sh"
}

main "$@"
