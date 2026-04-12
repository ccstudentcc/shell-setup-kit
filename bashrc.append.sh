# shellcheck shell=bash
# Bash interactive additions
[ -n "$BASH_VERSION" ] || return
case $- in
  *i*) ;;
  *) return ;;
esac

alias bat='batcat'
alias fd='fdfind'

# Modular, interactive-only enhancements
if [ -d "$HOME/.bashrc.d" ]; then
  for f in "$HOME/.bashrc.d/"*.sh; do
    # shellcheck disable=SC1090
    [ -r "$f" ] && . "$f"
  done
fi
