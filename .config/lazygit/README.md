# Lazygit 配置

[返回全局 README](../README.md)

本目录维护 Lazygit 的日常操作配置、提交审查布局以及独立的 Delta 渲染配置。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `config.yml` | 主配置：界面布局、自动 fetch、拓扑日志以及 Delta unified / side-by-side / rawGit 三种 diff 渲染器（按 `\|` 切换） |
| `delta.gitconfig` | Lazygit 专用 Delta 配色，使用终端当前 ANSI 色板（`syntax-theme = ansi`），与 `~/.gitconfig` 中的终端 `git diff` 主题解耦 |
| `review.yml` | `lazygit log`（别名 `gv`）专用覆盖配置，通过 `~/.zsh/functions/lazygit.zsh` 合并加载，提供单栏全高审查视图 |

## 联动说明

- 终端中运行 `lazygit` 使用 `config.yml`。
- 终端中运行 `lazygit log` 或 `gv` 时，由 [`.zsh/functions/lazygit.zsh`](../../.zsh/functions/lazygit.zsh) 自动追加 `--use-config-file "$HOME/.config/lazygit/config.yml,$HOME/.config/lazygit/review.yml"`。
- 因为 `delta.gitconfig` 跟随终端 ANSI 色板，使用 `switch_all_theme` 切换 WezTerm 配色后，Lazygit 的 diff 颜色会自动协调，无需单独修改本目录。
