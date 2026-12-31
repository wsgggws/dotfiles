# Homebrew 依赖管理

[返回全局 README](../README.md)

本目录维护 macOS 工具与应用的声明式清单，以及容错同步、逐项升级脚本。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `Brewfile` | 全部 `tap`、`brew`、`cask`、`npm` 依赖清单 |
| `brewsync.sh` | 按 `Brewfile` 逐项检查并安装缺失项；单项失败不中断后续安装，结束时输出缺失清单与日志 |
| `brew-upgrade-one-by-one.sh` | 逐个升级过期 formula，避免单个构建失败中断整批升级 |

## 常用命令

```bash
# 按 Brewfile 补装缺失依赖（别名：brewsync）
bash ~/.config/brew/brewsync.sh

# 导出本机当前 Homebrew 清单到 Brewfile（别名：brewbackup）
brew bundle dump --force --file="$HOME/.config/brew/Brewfile"

# 逐项升级过期 formula
bash ~/.config/brew/brew-upgrade-one-by-one.sh
```

## 维护说明

- `brewsync.sh` 默认关闭自动更新（`HOMEBREW_NO_AUTO_UPDATE=1`）且不顺带升级已安装包（`HOMEBREW_BUNDLE_NO_UPGRADE=1`），确保新机恢复与日常补装快速且幂等。
- 日志与缺失清单保存在 `~/.local/state/brewsync/<时间戳>-<PID>/`。
- 执行 `brewbackup` 后建议用 `yadm diff .config/brew/Brewfile` 核对变更，避免把临时安装的测试包混入长期清单。
