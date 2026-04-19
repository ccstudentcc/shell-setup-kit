# shellcheck shell=bash
[ -n "$BASH_VERSION" ] || return
case $- in
  *i*) ;;
  *) return ;;
esac

[ -f /usr/share/doc/fzf/examples/key-bindings.bash ] && . /usr/share/doc/fzf/examples/key-bindings.bash
[ -f /usr/share/doc/fzf/examples/completion.bash ] && . /usr/share/doc/fzf/examples/completion.bash
command -v direnv >/dev/null 2>&1 && eval "$(direnv hook bash)"

if [ -f "$HOME/.local/share/blesh/ble.sh" ]; then
  # shellcheck disable=SC1091
  source "$HOME/.local/share/blesh/ble.sh"
fi

if command -v atuin >/dev/null 2>&1; then
  export ATUIN_NOBIND="true"
  eval "$(atuin init bash)"
fi
