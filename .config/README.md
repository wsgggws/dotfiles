# macOS Dotfiles（yadm）

由 [yadm](https://yadm.io/) 管理的个人 macOS 开发环境配置仓库，涵盖 Shell、终端、tmux、Git / Lazygit、Yazi、统一主题、Homebrew、Alfred、Rime 输入法以及本机后台服务。

## 设计与维护原则

- **单一数据源**：每项配置和脚本只在唯一位置维护，兼容入口仅使用符号链接或极简包装脚本（例如 `.config/terminal/projects.sh` → `.zsh/scripts/projects.sh`，`.config/yazi/scripts/rg-fzf-open` → `.config/terminal/bin/rg-fzf-open`）。
- **入口薄、模块清**：`.zshrc` 只维护加载顺序；环境变量放 `.zsh/env.zsh`，工具集成放 `.zsh/config/integrations.zsh`，别名与函数分离。
- **跨架构与可移植**：不硬编码本机用户名或单一 Homebrew 路径，兼容 Apple Silicon（`/opt/homebrew`）与 Intel（`/usr/local`），缺少可选工具时安全跳过。
- **私密与本机状态隔离**：凭据、本机覆盖、历史记录、应用数据库和学习词库不进入 Git（详见下方[本机隔离边界](#本机隔离边界)）。
- **提交前自动守卫**：通过 yadm 专属 `pre-commit` hook 在提交前校验 Git 暂存区，防止冲突标记或语法错误入库。

## 快速开始

### 新 Mac 一键恢复

```bash
/bin/bash -c 'installer=$(mktemp -t dotfiles-install) || exit; trap '\''rm -f "$installer"'\'' EXIT; curl -fsSL --connect-timeout 15 --max-time 120 https://raw.githubusercontent.com/wsgggws/dotfiles/main/.config/yadm/install.sh -o "$installer" && /bin/bash "$installer"'
```

### 日常同步与维护命令

| 命令 | 说明 |
| --- | --- |
| `macsync` | 同步 dotfiles、补装 Brewfile 依赖、更新 pre-commit hook 并重建 `bat` 缓存 |
| `yadm bootstrap` | 仅补装依赖与本地链接，不执行 `yadm pull` |
| `brewsync` | 按 `~/.config/brew/Brewfile` 逐项检查并补装缺失软件 |
| `brewbackup` | 将当前本机 Homebrew 安装清单导出回 `~/.config/brew/Brewfile` |
| `switch_all_theme <主题>` | 一键切换 WezTerm、tmux、Neovim、fzf、bat、delta 与 Alfred 配色 |

## 模块索引

下表覆盖本仓库追踪的所有配置模块，点击可直接跳转到对应模块的详细说明或配置文件：

| 分类 | 模块 | 说明 | 详细文档 / 入口 |
| --- | --- | --- | --- |
| **仓库与安装** | yadm 同步与校验 | 新机安装、bootstrap、pre-commit 语法与冲突检查、自动化测试 | [.config/yadm/README.md](yadm/README.md) |
| **包管理** | Homebrew | `Brewfile` 清单、逐项容错安装 `brewsync.sh`、逐项升级脚本 | [.config/brew/README.md](brew/README.md) |
| **Shell** | Zsh 体系 | `.zshrc` 加载顺序、环境变量、别名、函数、补全、fzf 与插件集成 | [.zsh/README.md](../.zsh/README.md) · [.zsh/AGENTS.md](../.zsh/AGENTS.md) |
| **Shell / 终端** | 终端共用入口 | 项目登记路由（Conda / tmux）与跨工具内容搜索 `rgf` | [.config/terminal/README.md](terminal/README.md) |
| **主题体系** | 一键主题切换 | `LuZhu`、`QingShan`、`HuangPao`、`Dracula`、`Catppuccin` 跨工具联动 | [.zsh/functions/THEME_SWITCHING.md](../.zsh/functions/THEME_SWITCHING.md) |
| **终端复用** | tmux | oh-my-tmux 本地配置、窗口选择器、实时预览、pane hook 与配色 | [.config/tmux/README.md](tmux/README.md) · [.tmux.conf.local](../.tmux.conf.local) |
| **终端模拟器** | WezTerm | 主力终端 WezTerm 配置与自定义配色（`~/.config/wezterm/colors/`） | [.wezterm.lua](../.wezterm.lua) |
| **提示符与工具** | Starship / bat / fzf | 终端提示符、`bat` 高亮配置与主题、`fzf` 集成与共享配色 | [.config/starship.toml](starship.toml) · [.config/bat/config](bat/config) · [.config/fzf/theme.sh](fzf/theme.sh) |
| **Git 工作流** | Git / delta / Lazygit | 全局 `.gitconfig`、`delta` 主题、Lazygit 常规与 review 视图 | [.gitconfig](../.gitconfig) · [.config/lazygit/README.md](lazygit/README.md) |
| **文件管理** | Yazi | 终端文件管理器、快捷键、预览器、主题与 `rgf` 搜索联动 | [.config/yazi/README.md](yazi/README.md) |
| **Python 工具** | Conda / Ruff / IPython | Conda 镜像源、Ruff 全局规范、IPython 启动自动导入 | [.condarc](../.condarc) · [.config/ruff/ruff.toml](ruff/ruff.toml) · [.ipython/profile_default/ipython_config.py](../.ipython/profile_default/ipython_config.py) |
| **效率启动器** | Alfred 6 | Alfred 6 本机维护、全局 App 快捷键构建、主题切换与 `terminal-to-tmux` | [.config/alfred/README.md](alfred/README.md) · [app-hotkeys](alfred/app-hotkeys/README.md) · [themes](alfred/themes/README.md) |
| **输入法** | Rime（鼠须管五笔 86） | 五笔 86 配置、专业词库维护、雾凇反查快照与部署脚本 | [.config/Rime/README.md](Rime/README.md) |
| **后台服务** | FlClash 与 macOS 服务 | FlClash 节点故障切换 LaunchAgent 与本机后台服务清单 | [.config/flclash-failover/README.md](flclash-failover/README.md) · [.config/mac-services/README.md](mac-services/README.md) |

## 独立维护的外部仓库

以下配置以独立 Git 仓库维护，`macsync` / `yadm bootstrap` 仅在缺失时浅克隆，不覆盖本地状态：

- Neovim：`~/.config/nvim`（`wsgggws/nvim`）
- oh-my-tmux：`~/.tmux`（`gpakosz/.tmux`，符号链接 `~/.tmux.conf` → `.tmux/.tmux.conf`）
- 原生主题源码：`~/github/LuZhu.nvim`、`~/github/QingShan.nvim`、`~/github/HuangPao.nvim`

## 本机隔离边界

以下内容由 [`.gitignore`](../.gitignore) 和各子目录 `.gitignore` 明确排除，**不纳入 yadm**：

- 凭据与本机覆写：`~/.zsh/secret.env`（参考 [secret.env.example](../.zsh/secret.env.example)）、`~/.zsh/local.env`（参考 [local.env.example](../.zsh/local.env.example)）
- 本机部署脚本与历史：`~/.zsh/functions/deploy.zsh`、`~/.zsh/scripts/gitlab_publish_k8s.py`、`~/.zsh_history*`、`~/.zprofile`
- 本机应用状态与备份：Alfred 数据库与偏好、Rime 学习词库与 `~/Library/Rime` 符号链接、日志目录 `~/.local/state/`

## 验证与提交前检查

修改任意配置后，可执行以下命令做全量静态检查与自动化测试（均在隔离的临时目录运行，不修改本机真实环境）：

```bash
# 1. 对所有 yadm 追踪文件运行 pre-commit（冲突标记 + shell/Python/Ruby/TOML/JSON/plist 语法）
yadm enter pre-commit run --all-files --config .config/yadm/pre-commit-config.yaml

# 2. 运行 yadm 安装、同步与校验测试
python3 -m unittest discover -s ~/.config/yadm/tests -v

# 3. 运行 Rime 词库与引擎测试（修改 Rime 配置时）
python3 -m unittest discover -s ~/.config/Rime/tests -v
```
