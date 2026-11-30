# Homebrew 补全位于原生前缀，缓存缺失时自动创建。
typeset -U fpath
if [[ -n ${HOMEBREW_PREFIX:-} ]]; then
  fpath=("$HOMEBREW_PREFIX/share/zsh/site-functions"
         "$HOMEBREW_PREFIX/share/zsh-completions" $fpath)
fi
autoload -Uz compinit
if mkdir -p "${XDG_CACHE_HOME:-$HOME/.cache}/zsh"; then
  # -i 忽略不安全的目录，避免新机器启动时阻塞在交互确认。
  compinit -i -d "${XDG_CACHE_HOME:-$HOME/.cache}/zsh/compdump"
else
  compinit -i -D
fi
