autoload -Uz compinit
compinit

[ -f /usr/share/doc/fzf/examples/key-bindings.zsh ] && . /usr/share/doc/fzf/examples/key-bindings.zsh
[ -f /usr/share/doc/fzf/examples/completion.zsh ] && . /usr/share/doc/fzf/examples/completion.zsh
command -v direnv >/dev/null 2>&1 && eval "$(direnv hook zsh)"

if command -v atuin >/dev/null 2>&1; then
  eval "$(atuin init zsh)"
fi

[ -f "$HOME/.p10k.zsh" ] && source "$HOME/.p10k.zsh"
