#!/bin/bash
# 在 yadm 恢复配置或编辑 YAML 后重新编译并通知鼠须管加载。
set -euo pipefail
rime_dir="$(cd "$(dirname "$0")" && pwd -P)"
if ! command -v python3 >/dev/null 2>&1; then
  echo '生成个人词库需要 Python 3；请先执行 brew install python。' >&2
  exit 1
fi
# 离线校验固定的雾凇快照并生成个人词条，不访问网络。
python3 "$rime_dir/manage_vocabulary.py" build
if [[ -d "$HOME/Library/Input Methods/Squirrel.app" ]]; then
  squirrel_app="$HOME/Library/Input Methods/Squirrel.app"
elif [[ -d '/Library/Input Methods/Squirrel.app' ]]; then
  squirrel_app='/Library/Input Methods/Squirrel.app'
else
  echo '请先运行 ~/.config/Rime/install.sh 安装鼠须管。' >&2
  exit 1
fi
"$squirrel_app/Contents/MacOS/rime_deployer" --build \
  "$rime_dir" "$squirrel_app/Contents/SharedSupport" "$rime_dir/build"
"$squirrel_app/Contents/MacOS/Squirrel" --reload
