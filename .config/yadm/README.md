# yadm 安装、同步与提交前校验

[返回全局 README](../README.md)

本目录维护 dotfiles 的新机恢复入口、日常同步流程、提交前检查（pre-commit）以及对应的自动化测试。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `install.sh` | 新机恢复与日常 `macsync` 共用入口；兼容 macOS 自带 Bash 3.2 与 Apple Silicon / Intel |
| `bootstrap` | `yadm clone --bootstrap` / `yadm bootstrap` 标准入口，调用 `install.sh --no-sync` |
| `install-pre-commit.sh` | 仅为当前 yadm 仓库安装 `pre-commit` hook，保留已有 legacy hook |
| `pre-commit-config.yaml` | 本地 `pre-commit` 配置，定义冲突检查与语法检查两个 hook |
| `checks.py` | 直接读取 Git 暂存区（index）内容进行校验，避免工作区与暂存区不一致 |
| `tests/test_setup.py` | 在隔离的临时 `HOME` 与伪命令下测试安装、幂等重跑、失败继续与 `man-pager` 回退 |
| `tests/test_checks.py` | 在独立临时 Git 仓库中测试冲突标记拦截、语法检查与真实 hook 行为 |

## 校验范围

`checks.py` 仅使用 Python 标准库与本机解释器，不下载外部依赖、不执行配置文件中的命令：

- **冲突标记检查（`conflicts`）**：拒绝未合并的索引条目，扫描所有追踪文本文件中的 `<<<<<<<` / `=======` / `>>>>>>>` / `|||||||` 标记（跳过二进制文件与符号链接）。
- **语法检查（`syntax`）**：对暂存文件执行静态语法解析：
  - Shell（`zsh -n` / `bash -n` / `sh -n`，其中 `.zsh/scripts/projects.sh` 同时校验 bash 和 zsh）
  - Python（`ast.parse`）
  - Ruby（`ruby -c`）
  - TOML（`tomllib.loads`）
  - JSON / `.alfredappearance`（`json.loads`）
  - Property List `.plist`（`plistlib.loads`）

## 常用命令

```bash
# 安装或刷新 yadm 仓库的 pre-commit hook
bash ~/.config/yadm/install-pre-commit.sh

# 手动对全部追踪文件执行检查
yadm enter pre-commit run --all-files --config .config/yadm/pre-commit-config.yaml

# 运行单元测试
python3 -m unittest discover -s ~/.config/yadm/tests -v
```
