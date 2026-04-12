# shellcheck shell=bash
# atuin (interactive only)
[ -n "$BASH_VERSION" ] || return
case $- in
  *i*) ;;
  *) return ;;
esac

if [ -d "$HOME/.atuin/bin" ]; then
  case ":$PATH:" in
    *":$HOME/.atuin/bin:"*) ;;
    *) PATH="$HOME/.atuin/bin:$PATH" ;;
  esac
fi

if command -v atuin >/dev/null 2>&1; then
  # Disable default bindings, then set explicit keybindings after init
  export ATUIN_NOBIND="true"
  eval "$(atuin init bash)"
  if type -t atuin-bind >/dev/null 2>&1; then
    atuin-bind '\C-r' atuin-search
    atuin-bind '\e[A' atuin-up-search
    atuin-bind '\eOA' atuin-up-search
  fi
fi
