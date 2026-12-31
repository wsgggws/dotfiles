#!/usr/bin/env bash
set -uo pipefail

command -v brew >/dev/null 2>&1 || {
  echo "未找到 Homebrew" >&2
  exit 2
}

FORMULAE=()
while IFS= read -r pkg; do
  [[ -n "$pkg" ]] && FORMULAE+=("$pkg")
done < <(brew outdated --formula)

echo "🍺 需要升级的 formula 数量: ${#FORMULAE[@]}"
echo "--------------------------------"

if [[ ${#FORMULAE[@]} -eq 0 ]]; then
  echo "🎉 所有 formula 已是最新！"
  exit 0
fi

FAILED=()
for pkg in "${FORMULAE[@]}"; do
  echo
  echo "🔄 正在升级: $pkg"
  if brew upgrade "$pkg"; then
    echo "✅ 成功: $pkg"
  else
    echo "❌ 失败: $pkg" >&2
    FAILED+=("$pkg")
  fi
done

echo
echo "--------------------------------"
if [[ ${#FAILED[@]} -eq 0 ]]; then
  echo "🎉 所有 formula 升级完成！"
  exit 0
fi

echo "⚠️ 以下 formula 升级失败：" >&2
for p in "${FAILED[@]}"; do
  echo "  - $p" >&2
done
exit 1
