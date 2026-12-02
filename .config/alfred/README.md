# Alfred 6 本机维护

运行应用为 `/Applications/Alfred 6.app`；Alfred 和 Preferences 的 bundle ID
分别仍为 `com.runningwithcrayons.Alfred`、`com.runningwithcrayons.Alfred-Preferences`。
脚本按 bundle ID 调用应用，避免绑定主版本的安装路径。

## 数据与配置

`~/Library/Application Support/Alfred/prefs.json` 中的 `current` 指向当前
`Alfred.alfredpreferences`，`localhash` 指定本机设置目录。当前使用默认数据位置。

| 内容 | 维护位置 |
| --- | --- |
| Workflows、片段、自定义主题与通用设置 | 当前 `Alfred.alfredpreferences` 包 |
| 主快捷键、外观选择、剪贴板开关等本机设置 | 包内 `preferences/local/<localhash>/` |
| 剪贴板历史、学习记录与片段索引 | `~/Library/Application Support/Alfred/Databases/` |
| Workflow 持久化数据、自动化资源 | 同一数据目录下的 `Workflow Data/`、`Automation/` |
| 本机应用偏好 | `~/Library/Preferences/com.runningwithcrayons.Alfred*.plist` |
| 跨工具主题切换 | `themes/`，见其中 README |
| 全局 App 快捷键配置、构建与打包 | `app-hotkeys/`，见其中 README |
| Alfred 运行命令并定位 tmux | `terminal-to-tmux` |

应用数据可能含剪贴板、令牌和账号信息，独立保留在本机，不加入 yadm。
可复用的脚本、配置模板和说明在本目录维护。

## 从 Alfred 5 迁移

2026-12-02 已核对 Alfred 6 的 9 个 workflow、4 套自定义主题及 1413 条片段。
迁移时本机标识发生变化，旧标识下的 10 份设置已迁至 `prefs.json` 当前标识目录，
包括原主快捷键 `⌘Space`、LuZhu 外观、剪贴板历史开关和片段自动展开设置。
开机启动指向 Alfred 6。主题脚本也按当前标识定位，不向旧目录写入。

迁移前在 Alfred 退出状态下完整备份数据目录和本机偏好，并校验 SHA-256；
备份保存在 `~/.local/state/alfred-migrations/20261202T145403/`，权限仅本账户可访问。
`manifest.json` 记录文件校验和，`migration.json` 记录本机标识目录迁移。
恢复时先退出 Alfred，再按备份内容恢复数据及 `prefs.json`，保留恢复前的现有目录。

旧应用只移到废纸篓，不删除共用的 Application Support、Preferences、Databases
或许可证文件。不要使用会清除共用数据的应用清理器或 `brew uninstall --zap`。
macOS 的辅助功能等隐私权限由系统管理，升级后如提示未授权，需在系统设置中
单独允许 Alfred 6；不复制或改写系统权限数据库。

官方迁移说明：https://www.alfredapp.com/help/getting-started/migration/

## 回车只复制、不粘贴

先检查 `Features → Clipboard History → Advanced → Auto-paste on return`。
它控制剪贴板历史的回车动作，与单个 workflow 的 Copy to Clipboard 输出设置独立。

2026-12-02 排查确认：该开关已启用，但系统里遗留的 Alfred 授权记录失效，
表现为辅助功能开关显示开启，Alfred 仍提示缺少权限，回车仅更新剪贴板。
通过系统设置移除失效条目、重新添加 `/Applications/Alfred 6.app` 并授权，
随后重启 Alfred、重新确认自动粘贴开关，用户已验证回车可直接输入。
授权修改可能需要 Touch ID，应由本机用户确认；不改写 TCC 数据库。

类似受影响的功能包括片段自动展开、workflow 模拟按键和选中文本操作。
本次同时核对了当前本机标识目录、主快捷键、剪贴板及片段设置、9 个 workflow
的 shell 脚本语法和系统解释器路径，没有发现过时 Alfred 5 路径或缺失解释器。
这些配置检查不能替代每个 workflow 的完整交互测试。

Pretty JSON、GitHub Repos、Localport 的 5 个剪贴板输出节点原配置均为仅复制，
不会跟随历史查看器的自动粘贴开关；保留原行为。
原有片段中 1405 条设置了 `dontautoexpand`，8 条允许自动展开；在查看器中选取
和自动键入展开是两个独立功能，不因修复剪贴板而批量启用自动展开。
诊断用的临时片段已清理。

官方说明：[剪贴板行为](https://www.alfredapp.com/help/features/clipboard/)、
[权限失效与重新授权](https://www.alfredapp.com/help/getting-started/permissions/#regrant)。
