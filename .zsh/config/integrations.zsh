# 工具尚未安装时跳过，保证新机器仍能正常打开 shell。
[[ -t 0 && -r "$HOME/.fzf.zsh" ]] && source "$HOME/.fzf.zsh"
(( $+commands[zoxide] )) && eval "$(zoxide init --cmd j zsh)"
if [[ -t 0 && ${TERM:-dumb} != dumb ]] && (( $+commands[starship] )); then
  eval "$(starship init zsh)"
fi

if [[ -n ${HOMEBREW_PREFIX:-} ]]; then
  wezterm_shell_integration="$HOMEBREW_PREFIX/etc/profile.d/wezterm.sh"
  [[ -r $wezterm_shell_integration ]] && source "$wezterm_shell_integration"
  unset wezterm_shell_integration
fi
if (( $+commands[mole] )); then
  mole_completion="$(mole completion zsh 2>/dev/null)" && eval "$mole_completion"
  unset mole_completion
fi

if [[ -n ${HOMEBREW_PREFIX:-} ]]; then
  plugin="$HOMEBREW_PREFIX/share/zsh-autosuggestions/zsh-autosuggestions.zsh"
  [[ -r $plugin ]] && source "$plugin"
  # 语法高亮最后加载，确保已经注册所有 widget。
  plugin="$HOMEBREW_PREFIX/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh"
  [[ -r $plugin ]] && source "$plugin"
  unset plugin
fi
true
