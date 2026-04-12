# shellcheck shell=bash
# ble.sh (interactive only)
[ -n "$BASH_VERSION" ] || return
case $- in
  *i*) ;;
  *) return ;;
esac

if [ -f "$HOME/.local/share/blesh/ble.sh" ]; then
  # shellcheck disable=SC1091
  source "$HOME/.local/share/blesh/ble.sh"
fi
