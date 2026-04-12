#!/usr/bin/env bash
set -euo pipefail

TOOLKIT_NAME="shell-setup-kit"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/${TOOLKIT_NAME}"
BACKUP_DIR="${STATE_DIR}/backup"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/${TOOLKIT_NAME}"
BASHRC="${HOME}/.bashrc"
MANAGED_SNIPPET="${CONFIG_DIR}/bashrc.append.sh"
MANAGED_PATHS_FILE="${STATE_DIR}/managed-paths.txt"
BACKUP_MAP_FILE="${STATE_DIR}/backup-map.tsv"
APT_STATE_FILE="${STATE_DIR}/apt-packages.txt"
META_FILE="${STATE_DIR}/metadata.env"
BEGIN_MARK="# >>> ${TOOLKIT_NAME} >>>"
END_MARK="# <<< ${TOOLKIT_NAME} <<<"

KEEP_PACKAGES=0
KEEP_BLE=0
KEEP_ATUIN=0
KEEP_BASHRC_D=0
KEEP_UV=0
KEEP_SHELL=0
MANAGED_BLE=0
MANAGED_ATUIN=0

usage() {
  cat <<'EOF'
Usage: bash uninstall.sh [options]

Options:
  --keep-packages   Keep apt packages installed by this repo
  --keep-ble        Keep ble.sh installed by this repo
  --keep-atuin      Keep Atuin installed by this repo
  --keep-bashrc-d   Keep copied ~/.bashrc.d scripts
  --keep-uv         Keep copied ~/.config/uv/uv.toml
  --keep-shell      Keep the managed ~/.bashrc block and copied snippet
  -h, --help        Show this help

Legacy environment variables are still supported:
  SKIP_BASHRC_D=1
  SKIP_BLE_REMOVE=1
  SKIP_ATUIN_REMOVE=1
  SKIP_UV_REMOVE=1
EOF
}

log() {
  printf '[%s] %s\n' "${TOOLKIT_NAME}" "$*"
}

die() {
  printf '[%s] %s\n' "${TOOLKIT_NAME}" "$*" >&2
  exit 1
}

is_true() {
  case "${1:-}" in
    1 | true | TRUE | yes | YES | y | Y) return 0 ;;
    *) return 1 ;;
  esac
}

load_env_defaults() {
  if is_true "${SKIP_BASHRC_D:-}"; then
    KEEP_BASHRC_D=1
  fi
  if is_true "${SKIP_BLE_REMOVE:-}"; then
    KEEP_BLE=1
  fi
  if is_true "${SKIP_ATUIN_REMOVE:-}"; then
    KEEP_ATUIN=1
  fi
  if is_true "${SKIP_UV_REMOVE:-}"; then
    KEEP_UV=1
  fi
}

parse_args() {
  while (($# > 0)); do
    case "$1" in
      --keep-packages) KEEP_PACKAGES=1 ;;
      --keep-ble) KEEP_BLE=1 ;;
      --keep-atuin) KEEP_ATUIN=1 ;;
      --keep-bashrc-d) KEEP_BASHRC_D=1 ;;
      --keep-uv) KEEP_UV=1 ;;
      --keep-shell) KEEP_SHELL=1 ;;
      -h | --help)
        usage
        exit 0
        ;;
      *)
        die "unknown option: $1"
        ;;
    esac
    shift
  done
}

load_metadata() {
  if [[ -f "${META_FILE}" ]]; then
    # shellcheck disable=SC1090
    source "${META_FILE}"
  fi
}

remove_bashrc_block() {
  local temp_file

  [[ -f "${BASHRC}" ]] || return 0
  temp_file="${BASHRC}.${TOOLKIT_NAME}.$$.tmp"

  awk -v begin="${BEGIN_MARK}" -v end="${END_MARK}" '
    $0 == begin { skip = 1; next }
    $0 == end { skip = 0; next }
    !skip { print }
  ' "${BASHRC}" >"${temp_file}"

  mv "${temp_file}" "${BASHRC}"
}

lookup_backup_path() {
  local target_path="$1"

  awk -F '\t' -v target="${target_path}" '$1 == target { print $2; exit }' "${BACKUP_MAP_FILE}"
}

restore_or_remove_file() {
  local target_path="$1"
  local backup_path=""

  if [[ -f "${BACKUP_MAP_FILE}" ]]; then
    backup_path="$(lookup_backup_path "${target_path}")"
  fi

  if [[ -n "${backup_path}" && -e "${backup_path}" ]]; then
    mkdir -p "$(dirname "${target_path}")"
    cp -a "${backup_path}" "${target_path}"
  else
    rm -f "${target_path}"
  fi
}

path_category() {
  case "$1" in
    "${HOME}/.bashrc.d/"*) printf 'bashrcd' ;;
    "${HOME}/.config/uv/uv.toml") printf 'uv' ;;
    "${MANAGED_SNIPPET}") printf 'shell' ;;
    *) printf 'other' ;;
  esac
}

remove_managed_paths() {
  local target_path
  local category

  [[ -f "${MANAGED_PATHS_FILE}" ]] || return 0

  while IFS= read -r target_path; do
    [[ -n "${target_path}" ]] || continue
    category="$(path_category "${target_path}")"

    case "${category}" in
      bashrcd)
        ((KEEP_BASHRC_D == 0)) || continue
        ;;
      uv)
        ((KEEP_UV == 0)) || continue
        ;;
      shell)
        ((KEEP_SHELL == 0)) || continue
        ;;
      *)
        continue
        ;;
    esac

    restore_or_remove_file "${target_path}"
  done <"${MANAGED_PATHS_FILE}"
}

remove_ble() {
  if ((KEEP_BLE == 0)) && ((MANAGED_BLE == 1)); then
    rm -rf "${HOME}/.local/share/blesh"
  fi
}

remove_atuin() {
  if ((KEEP_ATUIN == 0)) && ((MANAGED_ATUIN == 1)); then
    rm -rf "${HOME}/.atuin"
  fi
}

remove_apt_packages() {
  local packages=()
  local package

  ((KEEP_PACKAGES == 0)) || return 0
  [[ -f "${APT_STATE_FILE}" ]] || return 0

  while IFS= read -r package; do
    [[ -n "${package}" ]] || continue
    if dpkg -s "${package}" >/dev/null 2>&1; then
      packages+=("${package}")
    fi
  done <"${APT_STATE_FILE}"

  if ((${#packages[@]} == 0)); then
    return 0
  fi

  log "removing apt packages: ${packages[*]}"
  sudo apt-get remove -y "${packages[@]}"
}

cleanup_state() {
  if ((KEEP_PACKAGES == 0)); then
    rm -f "${APT_STATE_FILE}"
  fi

  if ((KEEP_BASHRC_D == 0)) && ((KEEP_UV == 0)) && ((KEEP_SHELL == 0)); then
    rm -f "${MANAGED_PATHS_FILE}" "${BACKUP_MAP_FILE}"
    rm -rf "${BACKUP_DIR}"
  fi

  if ((KEEP_BLE == 0)) && ((KEEP_ATUIN == 0)); then
    rm -f "${META_FILE}"
  else
    cat >"${META_FILE}" <<EOF
MANAGED_BLE=$((KEEP_BLE == 1 ? MANAGED_BLE : 0))
MANAGED_ATUIN=$((KEEP_ATUIN == 1 ? MANAGED_ATUIN : 0))
EOF
  fi

  if ((KEEP_SHELL == 0)); then
    rmdir "${CONFIG_DIR}" 2>/dev/null || true
  fi

  rmdir "${STATE_DIR}" 2>/dev/null || true
}

main() {
  load_env_defaults
  parse_args "$@"
  load_metadata

  if ((KEEP_SHELL == 0)); then
    remove_bashrc_block
  fi

  remove_managed_paths
  remove_ble
  remove_atuin
  remove_apt_packages
  cleanup_state

  log "done"
}

main "$@"
