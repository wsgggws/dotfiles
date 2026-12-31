# Yazi 文件管理器配置

[返回全局 README](../README.md)

本目录维护终端文件管理器 [Yazi](https://yazi-rs.github.io/) 的核心行为、快捷键、主题风味与内容搜索入口。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `yazi.toml` | 主配置：三栏比例、排序、预览参数、并发任务数以及按 MIME/扩展名区分的打开规则（文本默认用 `nvim`） |
| `keymap.toml` | 快捷键追加配置（Yazi 26.x `prepend_keymap` 风格） |
| `theme.toml` | 主题风味选择（当前启用 `flavors/dracula.yazi`） |
| `scripts/rg-fzf-open` | 兼容包装入口，转调统一实现 [`.config/terminal/bin/rg-fzf-open`](../terminal/bin/rg-fzf-open) |

## 常用快捷键与 Shell 联动

- 终端中运行 `y`（定义在 [`.zsh/functions/yazi.zsh`](../../.zsh/functions/yazi.zsh)）启动 Yazi，退出时自动 `cd` 到最后停留目录并清理临时文件。
- `e`：用 `nvim` 打开当前高亮文件。
- `Ctrl+g`：在当前目录启动 `lazygit`，按 `q` 返回 Yazi。
- `Ctrl+f`：在当前目录通过 `rg + fzf` 实时搜索内容并跳转到 `nvim` 对应行列。
- `Ctrl+p`：按文件/目录名模糊跳转；`Ctrl+;`：在当前目录打开交互式 shell。
- `g` 前缀快速跳转：`gl`（`~/gitlab`）、`gh`（`~/github`）、`gd`（`~/Downloads`）、`gz`（`~/.zsh`）、`gc`（`~/.config`）、`gn`（`~/.config/nvim`）。
