#!/bin/bash
# Sequential retryable installer for a declarative, one-entry-per-line Brewfile.
set -uo pipefail
MANIFEST="${1:-$HOME/.config/brew/Brewfile}"
command -v brew >/dev/null || { echo '未找到 brew；本命令用于 Homebrew，不用于 MacPorts。' >&2; exit 2; }
[[ -r "$MANIFEST" ]] || { echo "无法读取: $MANIFEST" >&2; exit 2; }
TMP="$(mktemp -d)" || exit 2
trap 'rm -rf "$TMP"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_BUNDLE_NO_UPGRADE=1
# Prevent inherited skip lists from hiding missing packages.
unset HOMEBREW_BUNDLE_BREW_SKIP HOMEBREW_BUNDLE_CASK_SKIP HOMEBREW_BUNDLE_TAP_SKIP HOMEBREW_BUNDLE_MAS_SKIP
entries=(); labels=(); commands=()
while IFS= read -r line || [[ -n "$line" ]]; do
  [[ "$line" =~ ^[[:space:]]*(#.*)?$ ]] && continue
  if [[ "$line" =~ ^[[:space:]]*(brew|cask|tap|npm)[[:space:]]+\"([^\"]+)\" ]]; then
    kind="${BASH_REMATCH[1]}"; name="${BASH_REMATCH[2]}"; executable=''
    if [[ "$kind" == brew ]]; then
      case "$name" in
        act|aliyun-cli|asciidoctor|bash|bat|cmake|docker|eza|fd|ffmpeg|fzf|gdb|gh|git|git-filter-repo|go|goaccess|htop|hugo|jq|lazygit|lua|luarocks|mole|nmap|node|pre-commit|qemu|quien|resvg|ruff|rustup|shellcheck|sl|slides|starship|stylua|tmux|trash|tree|uv|wget|yadm|yazi|zoxide) executable="$name";;
        ripgrep) executable=rg;; neovim) executable=nvim;; git-delta) executable=delta;;
        cabal-install) executable=cabal;; rust) executable=rustc;;
      esac
    fi
    entries+=("$line"); labels+=("$kind $name"); commands+=("$executable")
  else
    echo "不支持的 Brewfile 行（请使用单行 tap/brew/cask/npm 声明）: $line" >&2
    exit 2
  fi
done < "$MANIFEST"
LOGROOT="${BREWSYNC_LOG_DIR:-$HOME/.config/brew/brewsync-logs}"
LOG="$LOGROOT/$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$LOG" || exit 2
present() {
  local i="$1"
  if [[ -n "${commands[$i]}" ]] && command -v "${commands[$i]}" >/dev/null 2>&1; then return 0; fi
  printf '%s\n' "${entries[$i]}" > "$TMP/Brewfile"
  brew bundle check --no-upgrade --file="$TMP/Brewfile" > "$TMP/check.log" 2>&1
}
for ((i=0; i<${#entries[@]}; i++)); do
  echo "[$((i+1))/${#entries[@]}] ${labels[$i]}"
  if present "$i"; then echo '  已存在，跳过'; continue; fi
  printf '%s\n' "${entries[$i]}" > "$TMP/Brewfile"
  if brew bundle install --no-upgrade --file="$TMP/Brewfile" 2>&1 | tee "$LOG/$((i+1)).log"; then
    echo '  安装步骤完成'
  else
    echo "  安装失败，继续下一项；日志: $LOG/$((i+1)).log"
  fi
done
: > "$LOG/missing.Brewfile"
echo; echo '最终核对中……'
for ((i=0; i<${#entries[@]}; i++)); do
  if ! present "$i"; then
    printf '%s\n' "${entries[$i]}" >> "$LOG/missing.Brewfile"
    cp "$TMP/check.log" "$LOG/$((i+1)).check.log"
    echo "仍未安装: ${labels[$i]}"
  fi
done
echo "日志目录: $LOG"
if [[ -s "$LOG/missing.Brewfile" ]]; then
  echo "未完成清单: $LOG/missing.Brewfile；可重新运行 brewsync 继续补装。"
  exit 1
fi
echo '全部项目已满足。'
