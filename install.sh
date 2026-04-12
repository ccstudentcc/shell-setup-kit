#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP_DIR="$REPO_ROOT/tmp"
BLE_TMP="$TMP_DIR/ble.sh"

mkdir -p "$TMP_DIR"

is_true() {
  case "${1:-}" in
    1|true|TRUE|yes|YES|y|Y) return 0 ;;
    *) return 1 ;;
  esac
}

ensure_sudo() {
  if ! sudo -n true 2>/dev/null; then
    echo "sudo is required for package installation."
    sudo -v
  fi
}

install_packages() {
  ensure_sudo
  sudo apt-get update
  sudo apt-get install -y \
    git curl ca-certificates jq unzip xz-utils ripgrep fd-find fzf bat tree \
    build-essential pkg-config libssl-dev libffi-dev zlib1g-dev libsqlite3-dev \
    python3-venv direnv
}

install_ble() {
  rm -rf "$BLE_TMP"
  git clone --recursive --depth 1 --shallow-submodules \
    https://github.com/akinomyoga/ble.sh "$BLE_TMP"
  make -C "$BLE_TMP" install PREFIX="$HOME/.local"
}

install_atuin() {
  curl --proto '=https' --tlsv1.2 -LsSf https://setup.atuin.sh | sh -s -- --non-interactive
  if ! is_true "${SKIP_ATUIN_IMPORT:-}"; then
    "$HOME/.atuin/bin/atuin" import auto || true
  fi
}

install_configs() {
  mkdir -p "$HOME/.bashrc.d"
  cp -r "$REPO_ROOT/bashrc.d/"* "$HOME/.bashrc.d/"

  if ! rg -q "bashrc.append.sh" "$HOME/.bashrc"; then
    cat "$REPO_ROOT/bashrc.append.sh" >> "$HOME/.bashrc"
  fi

  mkdir -p "$HOME/.config/uv"
  cp "$REPO_ROOT/uv/uv.toml" "$HOME/.config/uv/uv.toml"
}

main() {
  if ! is_true "${SKIP_PACKAGES:-}"; then
    install_packages
  fi

  if ! is_true "${SKIP_BLE:-}"; then
    install_ble
  fi

  if ! is_true "${SKIP_ATUIN:-}"; then
    install_atuin
  fi

  if ! is_true "${SKIP_CONFIGS:-}"; then
    install_configs
  fi

  echo "Done. Restart your shell or run: source ~/.bashrc"
}

main "$@"
