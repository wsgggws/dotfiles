# macOS 终端配置

## 在新 Mac 上恢复

在终端执行下面这一条命令。支持 Intel 和 Apple Silicon；Rosetta 终端会转为原生 arm64 执行。

```bash
/bin/bash -c 'installer=$(mktemp -t dotfiles-install) || exit; trap '\''rm -f "$installer"'\'' EXIT; curl -fsSL --connect-timeout 15 --max-time 120 https://raw.githubusercontent.com/wsgggws/dotfiles/main/.config/yadm/install.sh -o "$installer" && /bin/bash "$installer"'
```

这条命令下载入口脚本，然后依次完成：

1. 定位或安装原生 Homebrew 和 yadm。
2. 从 `wsgggws/dotfiles` 恢复配置；已有同名文件保持原样并报告差异。
3. 按 `~/.config/brew/Brewfile` 逐项安装工具和应用，并安装 yadm 提交前检查；单项失败不影响后面的安装。
4. 检出独立的 Neovim、oh-my-tmux、LuZhu、QingShan、HuangPao 仓库，建立 tmux 入口。
5. 准备 Miniconda、重建本机 bat 缓存、检查 zsh 初始化。
6. 汇总未完成步骤与日志位置，并提示需要手动恢复的内容。

已有配置且打开新 shell 后，可直接执行 **`macsync`** 继续补装或同步。
`yadm bootstrap` 只安装依赖，不执行 `yadm pull`。只补装 Brewfile 中的软件使用 `brewsync`。

**“出错继续”不等于“报告成功”**：所有独立步骤都会尝试，最后有未完成项时退出码为 1；
没有失败时为 0。日志保存在 `~/.local/state/dotfiles/` 和 `~/.local/state/brewsync/`。
重复运行跳过已有软件和独立仓库，不自动升级独立仓库、不覆盖本地未提交的配置。

Homebrew 首次安装需要 Command Line Tools 和管理员权限，缺少时安装器会报告失败。
按提示完成 `xcode-select --install` 或权限配置后，重新执行上面的命令即可。
不会自动复制 SSH 密钥、账号令牌、项目 Conda 环境，或替你登录应用、授予辅助功能权限。

## 按什么位置维护

`.zshrc` 只保留加载顺序。查一个设置时，从下面的表直接定位：

| 内容 | 文件 |
| --- | --- |
| PATH、Homebrew 前缀、编辑器、Docker 平台、MANPAGER | `.zsh/env.zsh` |
| 静态命令别名（按工具分组） | `.zsh/aliases.zsh` |
| 带参数或流程控制的命令 | `.zsh/functions/*.zsh` |
| 历史记录策略 | `.zsh/config/history.zsh` |
| 补全初始化与缓存 | `.zsh/config/completion.zsh` |
| 编辑命令行快捷键、光标 hook | `.zsh/config/keybindings.zsh` |
| fzf 的动态选项、颜色与预览 | `.zsh/config/fzf.zsh` |
| fzf 按命令选择候选与预览 | `.zsh/functions/fzf.zsh` |
| 编辑器 fzf 候选的文本检测与过滤规则 | `.zsh/scripts/fzf_editor_files.py` |
| fzf、zoxide、Starship 和 zsh 插件初始化 | `.zsh/config/integrations.zsh` |
| man 分页器及 bat 缓存兼容修复 | `.zsh/bin/man-pager` |
| 同步安装流程、yadm 标准入口 | `.config/yadm/install.sh`、`.config/yadm/bootstrap` |
| yadm 提交前检查及安装入口 | `.config/yadm/pre-commit-config.yaml`、`.config/yadm/checks.py`、`.config/yadm/install-pre-commit.sh` |
| Homebrew 安装清单与逐项安装器 | `.config/brew/Brewfile`、`.config/brew/brewsync.sh` |
| 项目登记及路径 / Conda / tmux 路由 | `.zsh/scripts/projects.sh` |

表中路径均相对于 HOME。`env.zsh` 放通用导出，工具的动态配置在对应 `config/`；
函数内部的临时变量、按需激活的代理变量仍在函数内部。

加载顺序：通用环境 → 私有/本机覆盖 → 补全与历史 → 函数 → 别名 → 按键 → fzf 配置 → 插件。
缺少可选软件时跳过初始化；新机器没有 Conda 时仍能进入项目目录。
历史记录、fzf Tab / Ctrl+R、项目自动激活和主题切换保持原有行为。

## 本机设置和凭据

- `~/.zsh/secret.env`：账号凭据，不提交。参考 `secret.env.example`。
- `~/.zsh/local.env`：本机专属覆盖，不提交。参考 `local.env.example`。
- 新机器默认不启用 HTTP 代理；本机已有代理时在 `local.env` 设置 `export ZSH_AUTO_PROXY=1`。
- `CONDA_HOME` 可以覆盖 Conda 安装目录；自动优先保留 `~/miniconda3`，否则使用 Homebrew Miniconda。
- `DOCKER_DEFAULT_PLATFORM=linux/amd64` 是项目镜像目标，与安装器识别 Mac 原生架构相互独立。
- 非标准 Homebrew 安装可以在安装时设置 `DOTFILES_BREW_PREFIX`。

修改后在当前终端执行 `source ~/.zshrc`。用 `ve` 编辑别名，`vz` 编辑加载入口。

## man 和 bat

bat 升级后，旧版本生成的二进制缓存可能无法读取；这是缓存格式兼容问题。
`man-pager` 会先保留手册原文，再调用 bat：遇到版本不兼容则重建一次缓存并重试；
仍然失败就提示原因并显示纯文本，不再出现手册正文完全为空的情况。
正常情况下仍保留当前高亮主题和交互分页。

也可以手动修复或检查：

```bash
bat cache --build
man trash
```

主题切换、安装器和 tmux 配色的维护说明见 `functions/THEME_SWITCHING.md`。

## 项目登记与独立配置

项目数据只维护在 `.zsh/scripts/projects.sh`。每个项目一个 `_terminal_project_match` 块，
改 `name=...` 会让默认 Conda 名称、tmux 会话名和部署目标跟随；不会自动重命名真实环境或仓库。
`.config/terminal/projects.sh` 是它的兼容符号链接，说明见 `.config/terminal/README.md`。

Neovim 配置和 oh-my-tmux 是独立 Git 仓库；同步器只在缺失时检出，不强制更新已有仓库。
`.zprofile`、OrbStack 生成的脚本、工作部署命令、测试探针仍按本机规则维护，
不把私人部署脚本或凭据自动迁移到新机器。

## 清理与验证

已移除空的兼容入口、仅含别名/导出的函数模块、已被当前源码取代的脚本副本。
历史快照移到 `~/.local/state/dotfiles/archive/`，不再混在活动配置目录中。
`.zsh/fzf/` 和 `.zsh/tests/` 是原有本机验证工具，不参与 shell 启动。
可移植安装器与分页器的测试跟随 yadm 放在 `.config/yadm/tests/`。

```bash
zsh -n ~/.zshrc ~/.fzf.zsh ~/.zsh/env.zsh ~/.zsh/config/*.zsh ~/.zsh/functions/*.zsh
bash -n ~/.config/yadm/install.sh ~/.config/brew/brewsync.sh ~/.zsh/bin/man-pager
python3 -m unittest discover -s ~/.config/yadm/tests -v
python3 -m unittest discover -s ~/.zsh/tests -p 'test_terminal_config.py'
python3 -m unittest discover -s ~/.zsh/fzf -p 'test_fzf_completion.py'
```

安装测试使用临时 HOME 和伪工具，覆盖两种架构的流程、重复执行和失败后继续。
分页器测试隔离 bat 缓存，覆盖真实不兼容缓存的重建与重建失败后的纯文本回退。
不在测试中安装软件、执行工作部署、切换当前主题或覆盖本机配置。

## 提交前检查

`macsync` 和 `yadm bootstrap` 在补装工具后安装本仓库的 `pre-commit` hook。
已有机器可直接安装，也可以手动对全部追踪文件运行检查：

```bash
bash ~/.config/yadm/install-pre-commit.sh
yadm enter pre-commit run --all-files --config .config/yadm/pre-commit-config.yaml
```

以后 `yadm commit` 自动检查 Git 暂存区快照：

- 拒绝未合并的索引，以及全部追踪文本文件中的合并冲突标记（包括 diff3 标记）。
- 对提交文件运行 zsh/bash/sh 语法检查；项目共用脚本同时检查 bash 和 zsh。
- 检查 Python、JSON、plist 和 Alfred 外观文件的语法。

检查仅读取暂存内容并解析语法，不执行配置文件中的命令，不自动修改或暂存文件。
二进制文件和符号链接目标不作为文本扫描；不读取未追踪的密钥或本机覆盖文件。
hook 仅安装到 yadm 仓库，已有 hook 由 pre-commit 保留；不设置全局 Git hooksPath。
配置以带字段名的 YAML 维护，检查实现只使用 Python 标准库及本机 shell，运行不下载依赖。
