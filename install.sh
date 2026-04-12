#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOLKIT_NAME="shell-setup-kit"
TMP_DIR="${REPO_ROOT}/tmp"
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

APT_PACKAGES=(
  git
  curl
  ca-certificates
  jq
  unzip
  xz-utils
  ripgrep
  fd-find
  fzf
  bat
  tree
  build-essential
  pkg-config
  libssl-dev
  libffi-dev
  zlib1g-dev
  libsqlite3-dev
  python3-venv
  direnv
)

INSTALL_PACKAGES=1
INSTALL_BLE=1
INSTALL_ATUIN=1
IMPORT_ATUIN=1
INSTALL_CONFIGS=1
RUN_APT_UPDATE=1
MANAGED_BLE=0
MANAGED_ATUIN=0

usage() {
  cat <<'EOF'
Usage: bash install.sh [options]

Options:
  --skip-packages      Skip apt package installation
  --skip-ble           Skip ble.sh installation
  --skip-atuin         Skip Atuin installation
  --skip-atuin-import  Skip `atuin import auto`
  --skip-configs       Skip shell and uv config copy
  --no-apt-update      Skip `apt-get update`
  -h, --help           Show this help

Legacy environment variables are still supported:
  SKIP_PACKAGES=1
  SKIP_BLE=1
  SKIP_ATUIN=1
  SKIP_ATUIN_IMPORT=1
  SKIP_CONFIGS=1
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
  if is_true "${SKIP_PACKAGES:-}"; then
    INSTALL_PACKAGES=0
  fi
  if is_true "${SKIP_BLE:-}"; then
    INSTALL_BLE=0
  fi
  if is_true "${SKIP_ATUIN:-}"; then
    INSTALL_ATUIN=0
  fi
  if is_true "${SKIP_ATUIN_IMPORT:-}"; then
    IMPORT_ATUIN=0
  fi
  if is_true "${SKIP_CONFIGS:-}"; then
    INSTALL_CONFIGS=0
  fi
}

parse_args() {
  while (($# > 0)); do
    case "$1" in
      --skip-packages) INSTALL_PACKAGES=0 ;;
      --skip-ble) INSTALL_BLE=0 ;;
      --skip-atuin) INSTALL_ATUIN=0 ;;
      --skip-atuin-import) IMPORT_ATUIN=0 ;;
      --skip-configs) INSTALL_CONFIGS=0 ;;
      --no-apt-update) RUN_APT_UPDATE=0 ;;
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

ensure_dirs() {
  mkdir -p "${TMP_DIR}" "${STATE_DIR}" "${BACKUP_DIR}" "${CONFIG_DIR}"
  touch "${MANAGED_PATHS_FILE}" "${BACKUP_MAP_FILE}" "${APT_STATE_FILE}"
}

load_metadata() {
  if [[ -f "${META_FILE}" ]]; then
    # shellcheck disable=SC1090
    source "${META_FILE}"
  fi
}

append_unique_line() {
  local file_path="$1"
  local value="$2"

  touch "${file_path}"
  if ! grep -Fqx "${value}" "${file_path}"; then
    printf '%s\n' "${value}" >>"${file_path}"
  fi
}

append_backup_entry() {
  local target_path="$1"
  local backup_path="$2"
  local line

  line="${target_path}"$'\t'"${backup_path}"
  if ! grep -Fqx "${line}" "${BACKUP_MAP_FILE}"; then
    printf '%s\n' "${line}" >>"${BACKUP_MAP_FILE}"
  fi
}

backup_target_if_needed() {
  local target_path="$1"
  local encoded_path
  local backup_path

  [[ -e "${target_path}" ]] || return 0

  if awk -F '\t' -v target="${target_path}" '$1 == target { found = 1 } END { exit(found ? 0 : 1) }' "${BACKUP_MAP_FILE}"; then
    return 0
  fi

  encoded_path="$(printf '%s' "${target_path}" | sed 's#/#__#g')"
  backup_path="${BACKUP_DIR}/${encoded_path}"
  cp -a "${target_path}" "${backup_path}"
  append_backup_entry "${target_path}" "${backup_path}"
}

install_managed_file() {
  local source_path="$1"
  local target_path="$2"

  mkdir -p "$(dirname "${target_path}")"
  backup_target_if_needed "${target_path}"
  cp "${source_path}" "${target_path}"
  append_unique_line "${MANAGED_PATHS_FILE}" "${target_path}"
}

remove_bashrc_block() {
  local temp_file

  [[ -f "${BASHRC}" ]] || return 0
  temp_file="${TMP_DIR}/bashrc.$$.tmp"

  awk -v begin="${BEGIN_MARK}" -v end="${END_MARK}" '
    $0 == begin { skip = 1; next }
    $0 == end { skip = 0; next }
    !skip { print }
  ' "${BASHRC}" >"${temp_file}"

  mv "${temp_file}" "${BASHRC}"
}

ensure_bashrc_block() {
  touch "${BASHRC}"
  remove_bashrc_block

  {
    printf '\n%s\n' "${BEGIN_MARK}"
    printf '[ -f "%s" ] && source "%s"\n' "${MANAGED_SNIPPET}" "${MANAGED_SNIPPET}"
    printf '%s\n' "${END_MARK}"
  } >>"${BASHRC}"
}

ensure_sudo() {
  if ! command -v sudo >/dev/null 2>&1; then
    die "sudo is required for package installation"
  fi

  if ! sudo -n true 2>/dev/null; then
    log "sudo is required for package installation"
    sudo -v
  fi
}

install_packages() {
  local missing_packages=()
  local package

  ensure_sudo

  for package in "${APT_PACKAGES[@]}"; do
    if ! dpkg -s "${package}" >/dev/null 2>&1; then
      missing_packages+=("${package}")
    fi
  done

  if ((${#missing_packages[@]} == 0)); then
    log "apt packages already present"
    return
  fi

  if ((RUN_APT_UPDATE == 1)); then
    log "running apt-get update"
    sudo apt-get update
  fi

  log "installing apt packages: ${missing_packages[*]}"
  sudo apt-get install -y "${missing_packages[@]}"

  for package in "${missing_packages[@]}"; do
    append_unique_line "${APT_STATE_FILE}" "${package}"
  done
}

install_ble() {
  local ble_checkout

  if [[ -f "${HOME}/.local/share/blesh/ble.sh" ]]; then
    log "ble.sh already present"
    return
  fi

  ble_checkout="${TMP_DIR}/ble-install-$(date +%s)-$$"

  git clone --recursive --depth 1 --shallow-submodules \
    https://github.com/akinomyoga/ble.sh "${ble_checkout}"
  make -C "${ble_checkout}" install PREFIX="${HOME}/.local"
  MANAGED_BLE=1
}

install_atuin() {
  if command -v atuin >/dev/null 2>&1 || [[ -x "${HOME}/.atuin/bin/atuin" ]]; then
    log "atuin already present"
  else
    curl --proto '=https' --tlsv1.2 -LsSf https://setup.atuin.sh | sh -s -- --non-interactive
    MANAGED_ATUIN=1
  fi

  if ((IMPORT_ATUIN == 1)); then
    "${HOME}/.atuin/bin/atuin" import auto
  fi
}

install_configs() {
  local file_name

  mkdir -p "${HOME}/.bashrc.d" "${HOME}/.config/uv"

  for file_name in 10-fzf.sh 20-direnv.sh 30-ble.sh.sh 40-atuin.sh; do
    install_managed_file "${REPO_ROOT}/bashrc.d/${file_name}" "${HOME}/.bashrc.d/${file_name}"
  done

  install_managed_file "${REPO_ROOT}/bashrc.append.sh" "${MANAGED_SNIPPET}"
  install_managed_file "${REPO_ROOT}/uv/uv.toml" "${HOME}/.config/uv/uv.toml"
  ensure_bashrc_block
}

write_metadata() {
  cat >"${META_FILE}" <<EOF
MANAGED_BLE=${MANAGED_BLE}
MANAGED_ATUIN=${MANAGED_ATUIN}
EOF
}

main() {
  load_env_defaults
  parse_args "$@"
  ensure_dirs
  load_metadata

  if ((INSTALL_PACKAGES == 1)); then
    install_packages
  fi

  if ((INSTALL_BLE == 1)); then
    install_ble
  fi

  if ((INSTALL_ATUIN == 1)); then
    install_atuin
  fi

  if ((INSTALL_CONFIGS == 1)); then
    install_configs
  fi

  write_metadata
  log "done. restart your shell or run: source ~/.bashrc"
}

main "$@"
