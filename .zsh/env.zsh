# 路径先初始化，后续所有工具均使用实际 Homebrew 前缀。
# 原生 Apple Silicon 优先 /opt/homebrew；Intel 优先 /usr/local。
typeset -U path PATH
if [[ -z ${HOMEBREW_PREFIX:-} ]]; then
  if [[ $CPUTYPE == arm64 && -x /opt/homebrew/bin/brew ]]; then
    export HOMEBREW_PREFIX=/opt/homebrew
  elif [[ -x /usr/local/bin/brew ]]; then
    export HOMEBREW_PREFIX=/usr/local
  elif (( $+commands[brew] )); then
    export HOMEBREW_PREFIX="$(brew --prefix)"
  fi
fi
if [[ -n ${HOMEBREW_PREFIX:-} ]]; then
  path=("$HOMEBREW_PREFIX/bin" "$HOMEBREW_PREFIX/sbin" $path)
fi
path=("$HOME/.local/bin" $path)

# 通用环境变量。机器专属覆盖放 local.env；凭据放 secret.env。
export EDITOR=nvim
export HOMEBREW_NO_AUTO_UPDATE=1
export HOMEBREW_NO_ENV_HINTS=1
export DOCKER_DEFAULT_PLATFORM=linux/amd64
export ZSH_AUTOSUGGEST_USE_FALLBACK=false
export MANPAGER="$HOME/.zsh/bin/man-pager"

# 保留旧机器的 ~/miniconda3；新机器使用 Homebrew 安装的 Miniconda。
if [[ ! -d ${CONDA_HOME:-$HOME/miniconda3} &&
      -d ${HOMEBREW_PREFIX:-/nonexistent}/Caskroom/miniconda/base ]]; then
  export CONDA_HOME="$HOMEBREW_PREFIX/Caskroom/miniconda/base"
fi
