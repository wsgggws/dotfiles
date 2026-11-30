# fzf 的安装目录取自 Homebrew 实际前缀，兼容 Intel 和 Apple Silicon。
if [[ -n ${HOMEBREW_PREFIX:-} ]]; then
  for integration in completion key-bindings; do
    script="$HOMEBREW_PREFIX/opt/fzf/shell/$integration.zsh"
    [[ -r $script ]] && source "$script"
  done
  unset integration script
fi
true
