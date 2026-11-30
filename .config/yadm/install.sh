#!/bin/bash
# 新机安装与日常同步共用一个入口。兼容 macOS 自带 Bash 3.2。
# 不使用 set -e：每一步单独记录结果，失败后继续其他步骤。
set -uo pipefail

DOTFILES_REPO=${DOTFILES_REPO:-https://github.com/wsgggws/dotfiles.git}
SYNC_FILES=1
case "${1:-}" in
  '') ;;
  --no-sync) SYNC_FILES=0 ;;
  -h|--help)
    echo '用法: bash ~/.config/yadm/install.sh [--no-sync]'
    echo '默认更新配置并补装依赖；--no-sync 只安装依赖，不执行 yadm pull。'
    exit 0 ;;
  *) echo "未知参数: $1" >&2; exit 2 ;;
esac

LOG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/dotfiles/$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$LOG_DIR" || exit 1
trap 'printf "\n已中断。已完成步骤保留，日志：%s\n" "$LOG_DIR"; exit 130' INT
trap 'exit 143' TERM
FAILED=()
STEP_NUMBER=0
BREW_READY=0

run_step() {
  local title=$1
  shift
  STEP_NUMBER=$((STEP_NUMBER + 1))
  local logfile="$LOG_DIR/$STEP_NUMBER.log"
  printf '\n[%s] %s\n' "$STEP_NUMBER" "$title"
  # 无人值守运行；需要密码、授权或登录的步骤应失败并在汇总中提示。
  if "$@" < /dev/null > "$logfile" 2>&1; then
    printf '  ✓ 完成\n'
  else
    FAILED+=("$title")
    printf '  ⚠ 未完成，继续下一步。日志：%s\n' "$logfile" >&2
    tail -n 6 "$logfile" >&2
  fi
}

ensure_homebrew() {
  # 选择原生架构，避免在 M 系列机器上误用 Intel Homebrew。
  case "$(uname -m)" in
    arm64) BREW_PREFIX=${DOTFILES_BREW_PREFIX:-/opt/homebrew} ;;
    x86_64) BREW_PREFIX=${DOTFILES_BREW_PREFIX:-/usr/local} ;;
    *) echo '不支持的 macOS 架构'; return 1 ;;
  esac

  if [[ ! -x "$BREW_PREFIX/bin/brew" ]]; then
    local installer="$LOG_DIR/homebrew-install.sh"
    curl -fsSL --connect-timeout 15 --max-time 120 \
      https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh \
      -o "$installer" || return
    NONINTERACTIVE=1 /bin/bash "$installer" || return
  fi
  export PATH="$BREW_PREFIX/bin:$BREW_PREFIX/sbin:$PATH"
  local shellenv
  shellenv=$("$BREW_PREFIX/bin/brew" shellenv) || return
  eval "$shellenv"
  BREW_READY=1
}

ensure_yadm() {
  command -v yadm >/dev/null && return 0
  [[ "$BREW_READY" == 1 ]] || { echo '原生 Homebrew 未就绪'; return 1; }
  brew install yadm
}

sync_dotfiles() {
  command -v yadm >/dev/null || { echo 'yadm 未就绪'; return 1; }
  if yadm rev-parse --git-dir >/dev/null 2>&1; then
    # 有本地改动时不自动 stash、覆盖或合并，避免丢失本机配置。
    if [[ -n "$(yadm status --porcelain --untracked-files=no)" ]]; then
      echo '配置存在未提交改动，跳过更新。请先检查 yadm status，再重跑 macsync。'
      return 1
    fi
    GIT_TERMINAL_PROMPT=0 yadm pull --ff-only || return
  else
    # yadm clone 会保留同名已有文件，不使用 -f 或强制 checkout。
    GIT_TERMINAL_PROMPT=0 yadm clone --no-bootstrap "$DOTFILES_REPO" || return
  fi
  if [[ -n "$(yadm status --porcelain --untracked-files=no)" ]]; then
    echo '已有配置与仓库不同，yadm 已保留原文件。请检查 yadm diff 后手动合并。'
    return 1
  fi
}

install_packages() {
  [[ "$BREW_READY" == 1 ]] || { echo '原生 Homebrew 未就绪'; return 1; }
  [[ -r "$HOME/.config/brew/brewsync.sh" ]] || { echo '缺少 brewsync.sh'; return 1; }
  /bin/bash "$HOME/.config/brew/brewsync.sh"
}

clone_if_missing() {
  local url=$1 destination=$2
  if [[ -d "$destination/.git" || -f "$destination/.git" ]]; then
    echo "已存在，保留：$destination"
    return 0
  fi
  if [[ -e "$destination" || -L "$destination" ]]; then
    echo "目标已存在且不是 Git 仓库，保留：$destination"
    return 1
  fi
  mkdir -p "$(dirname "$destination")" || return
  GIT_TERMINAL_PROMPT=0 git clone --depth 1 "$url" "$destination"
}

link_tmux() {
  [[ -f "$HOME/.tmux/.tmux.conf" ]] || { echo '缺少 oh-my-tmux 主配置'; return 1; }
  if [[ -L "$HOME/.tmux.conf" && -f "$HOME/.tmux.conf" ]]; then
    [[ "$HOME/.tmux.conf" -ef "$HOME/.tmux/.tmux.conf" ]] && return 0
  fi
  if [[ -e "$HOME/.tmux.conf" || -L "$HOME/.tmux.conf" ]]; then
    echo "$HOME/.tmux.conf 已存在且指向其他内容，保留原文件。"
    return 1
  fi
  ln -s .tmux/.tmux.conf "$HOME/.tmux.conf"
}

install_conda() {
  [[ -x "${CONDA_HOME:-$HOME/miniconda3}/bin/conda" ]] && return 0
  [[ "$BREW_READY" == 1 ]] || { echo '原生 Homebrew 未就绪'; return 1; }
  [[ -x "$(brew --prefix)/Caskroom/miniconda/base/bin/conda" ]] && return 0
  brew install --cask miniconda
}

rebuild_bat_cache() {
  command -v bat >/dev/null || { echo 'bat 尚未安装'; return 1; }
  bat cache --build
}

check_shell() {
  [[ -r "$HOME/.zshrc" ]] || { echo '缺少 .zshrc'; return 1; }
  # 全新非 TTY 环境中检查初始化，不启动应用、不执行项目部署。
  /bin/zsh -ic 'command -v macsync; command -v rgf; command -v y; [[ -x $MANPAGER ]]'
}

if [[ "$(uname -s)" != Darwin ]]; then
  echo '此安装入口用于 macOS。' >&2
  exit 2
fi
# Rosetta 终端中重新以原生 arm64 执行同一脚本。
if [[ "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" == 1 ]]; then
  exec /usr/bin/arch -arm64 /bin/bash "$0" "$@"
fi

export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_ENV_HINTS=1
run_step '安装或定位原生 Homebrew' ensure_homebrew
run_step '安装 yadm' ensure_yadm
if [[ "$SYNC_FILES" == 1 ]]; then
  run_step '同步 dotfiles（保留已有文件）' sync_dotfiles
fi
run_step '逐项补装 Brewfile 中的工具与应用' install_packages
run_step '安装 yadm 提交前检查' /bin/bash "$HOME/.config/yadm/install-pre-commit.sh"
run_step '准备 Neovim 独立配置' clone_if_missing \
  https://github.com/wsgggws/nvim.git "$HOME/.config/nvim"
run_step '准备 oh-my-tmux 主配置' clone_if_missing \
  https://github.com/gpakosz/.tmux.git "$HOME/.tmux"
run_step '建立 tmux 入口' link_tmux
for theme in LuZhu QingShan HuangPao; do
  run_step "准备 $theme 主题源码" clone_if_missing \
    "https://github.com/wsgggws/$theme.nvim.git" "$HOME/github/$theme.nvim"
done
run_step '准备 Miniconda（不复制项目环境）' install_conda
run_step '重建本机 bat 缓存' rebuild_bat_cache
run_step '检查 zsh 初始化' check_shell

printf '\n========== 同步结果 ==========\n'
if [[ ${#FAILED[@]} == 0 ]]; then
  printf '✓ 所有自动步骤已完成。\n'
else
  printf '⚠ 以下步骤尚未完成，可修复后重跑 macsync：\n'
  printf '  - %s\n' "${FAILED[@]}"
fi
printf '日志目录：%s\n' "$LOG_DIR"
printf '\n下一步：\n'
printf '  1. 打开新终端，或执行 source ~/.zshrc。\n'
printf '  2. 凭据自行配置到 ~/.zsh/secret.env；不从 Git 同步。\n'
printf '  3. 按需创建项目 Conda 环境；登录应用、授权辅助功能和输入法。\n'
printf '  4. 若 Homebrew 失败，先检查 xcode-select --install 和管理员权限。\n'
[[ ${#FAILED[@]} == 0 ]]
