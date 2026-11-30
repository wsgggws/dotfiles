# 在 fzf 注册按键之前选择 Emacs 模式。
bindkey -e
autoload -Uz edit-command-line
zle -N edit-command-line
bindkey '^e^e' edit-command-line

# 使用 hook，重复 source 不会覆盖其他 precmd，也不会重复注册。
_zsh_beam_cursor() { printf '\e[5 q'; }
autoload -Uz add-zsh-hook
add-zsh-hook -d precmd _zsh_beam_cursor
add-zsh-hook precmd _zsh_beam_cursor
