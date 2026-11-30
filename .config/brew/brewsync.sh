#!/bin/bash
# 逐项安装，失败后继续。每条 Brewfile 声明保持独立，便于定位和重试。
set -uo pipefail

MANIFEST=${1:-$HOME/.config/brew/Brewfile}
command -v brew >/dev/null || { echo '未找到 Homebrew，请先运行 macsync。' >&2; exit 2; }
[[ -r "$MANIFEST" ]] || { echo "无法读取：$MANIFEST" >&2; exit 2; }

WORKDIR=$(mktemp -d) || exit 2
trap 'rm -rf "$WORKDIR"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
LOG_DIR="${BREWSYNC_LOG_DIR:-$HOME/.local/state/brewsync}/$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$LOG_DIR" || exit 2

export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_BUNDLE_NO_UPGRADE=1
# 防止继承的跳过名单把缺失依赖误报为已安装。
unset HOMEBREW_BUNDLE_BREW_SKIP HOMEBREW_BUNDLE_CASK_SKIP
unset HOMEBREW_BUNDLE_TAP_SKIP HOMEBREW_BUNDLE_MAS_SKIP

ENTRIES=()
LABELS=()
INVALID=()
while IFS= read -r line || [[ -n "$line" ]]; do
  [[ "$line" =~ ^[[:space:]]*(#.*)?$ ]] && continue
  if [[ "$line" =~ ^[[:space:]]*(brew|cask|tap|npm)[[:space:]]+\"([^\"]+)\" ]]; then
    ENTRIES+=("$line")
    LABELS+=("${BASH_REMATCH[1]} ${BASH_REMATCH[2]}")
  else
    INVALID+=("$line")
    printf '⚠ 不支持的清单行，跳过并继续：%s\n' "$line" >&2
  fi
done < "$MANIFEST"

is_installed() {
  printf '%s\n' "${ENTRIES[$1]}" > "$WORKDIR/Brewfile"
  # 依据 Homebrew 的实际安装状态，不把同名系统命令误判为已安装。
  brew bundle check --no-upgrade --file="$WORKDIR/Brewfile" > "$WORKDIR/check.log" 2>&1
}

for ((index=0; index<${#ENTRIES[@]}; index++)); do
  printf '\n[%s/%s] %s\n' "$((index + 1))" "${#ENTRIES[@]}" "${LABELS[$index]}"
  if is_installed "$index"; then
    echo '  已安装，跳过'
    continue
  fi
  if brew bundle install --no-upgrade --file="$WORKDIR/Brewfile" \
      2>&1 | tee "$LOG_DIR/$((index + 1)).install.log"; then
    echo '  安装步骤完成'
  else
    echo "  ⚠ 安装失败，继续下一项；日志：$LOG_DIR/$((index + 1)).install.log" >&2
  fi
done

: > "$LOG_DIR/missing.Brewfile"
echo
echo '最终核对中……'
for ((index=0; index<${#ENTRIES[@]}; index++)); do
  if ! is_installed "$index"; then
    printf '%s\n' "${ENTRIES[$index]}" >> "$LOG_DIR/missing.Brewfile"
    cp "$WORKDIR/check.log" "$LOG_DIR/$((index + 1)).check.log"
    printf '⚠ 仍未安装：%s\n' "${LABELS[$index]}" >&2
  fi
done

printf '日志目录：%s\n' "$LOG_DIR"
if [[ ${#INVALID[@]} -gt 0 ]]; then
  printf '%s\n' "${INVALID[@]}" > "$LOG_DIR/invalid-lines.txt"
  echo '⚠ 部分清单行格式不支持，见 invalid-lines.txt。' >&2
fi
if [[ -s "$LOG_DIR/missing.Brewfile" || ${#INVALID[@]} -gt 0 ]]; then
  echo "⚠ 有未完成项，可重跑 brewsync；缺失清单：$LOG_DIR/missing.Brewfile" >&2
  exit 1
fi
echo '✓ 全部项目已满足。'
