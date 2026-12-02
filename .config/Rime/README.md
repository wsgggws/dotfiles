# 鼠须管：五笔 86

中文使用鼠须管五笔，英文使用系统 ABC，通过 Fn 或 Control + 空格切换。KeyboardHolder 按应用自动选择系统输入源；鼠须管内部不使用 Shift 切换中英文。需要查字时输入 `z` + 拼音，候选旁显示对应的五笔编码。

## 目录与 yadm

配置实际存放在 `~/.config/Rime`，鼠须管通过符号链接读取：

```text
~/Library/Rime → ../.config/Rime
```

yadm 只跟踪 `~/.config/Rime` 下的配置、原始码表和脚本。`~/Library/Rime` 链接由 `install.sh` 在本机创建，不纳入 yadm；`~/.gitignore` 排除该链接及迁移备份目录。链接使用相对路径，支持不同用户名的新电脑。

`.gitignore` 也放在 `~/.config/Rime`。`build/`、`sync/`、`*.userdb/`、`*.userdb.*`、`user.yaml`、`installation.yaml` 和日志为本机生成数据，不纳入 yadm。现有学习词库随本次目录迁移保留；新电脑不会自动恢复个人学习词库。

## 新电脑安装

要求 macOS 13 或更新版本、Python 3，并能访问 GitHub。安装和部署不需要管理员密码或 Xcode；Python 3 用于校验和生成个人词库，可通过 `brew install python` 安装。

1. 安装 yadm，并从自己的 dotfiles 仓库恢复配置：

   ```bash
   brew install yadm
   yadm clone <你的-dotfiles-仓库地址>
   ```

   此处使用 Homebrew 安装 yadm；已经安装 yadm 时跳过第一条命令。确认 `python3 --version` 可用，缺少时执行 `brew install python`。鼠须管程序安装本身不依赖 Homebrew。

2. 执行：

   ```bash
   ~/.config/Rime/install.sh
   ```

3. 首次安装后注销并重新登录。如菜单未出现，在“系统设置 → 键盘 → 文本输入 → 编辑 → ＋ → 简体中文”添加鼠须管，并保留 ABC。将“按下 Fn 键以”设为“更改输入法”，在“键盘快捷键 → 输入法”中保留 Control + 空格切换输入源。
4. 安装并启用 KeyboardHolder，允许辅助功能权限、开启登录时启动，按下表配置应用输入源。Rime 安装脚本不会安装 KeyboardHolder 或恢复它的应用规则。

系统输入源由 macOS 和 KeyboardHolder 管理；Fn、系统快捷键和 KeyboardHolder 设置需在新电脑上单独配置。

`install.sh` 会完成：

- 优先复用当前用户或系统已经安装的鼠须管，不覆盖或降级已有版本。
- 未安装时下载官方 **1.1.2** 安装包，校验固定 SHA-256、安装包签名和程序签名，安装到 `~/Library/Input Methods/Squirrel.app`。
- 创建 `~/Library/Rime` 相对链接。若该路径已有其他目录、文件或链接，先停止鼠须管，将原内容保存到 `~/Library/Rime.backup.XXXXXX/Rime`，再创建链接；不会删除旧配置或词库。
- 注册并启用简体鼠须管，编译五笔配置，启动程序并通知它加载配置。

脚本可重复运行，已有正确链接时不再备份，也不会修改 Fn 设置或禁用其他系统输入法。通过本脚本安装的鼠须管不登记为 Homebrew cask；可从鼠须管菜单检查程序更新。修改脚本中的下载版本时需同时更新对应 SHA-256。

## 更新与维护

| 操作 | 方法 |
|---|---|
| 新电脑安装、创建或修复链接 | `~/.config/Rime/install.sh` |
| 更新鼠须管程序 | 输入法菜单 → “检查更新…” |
| 修改配置后使其生效 | `~/.config/Rime/deploy.sh` 或菜单“重新部署” |
| 应用默认输入源、浏览器地址栏及开机启动 | KeyboardHolder 设置 |
| 同步自己保存的配置 | `yadm pull`，然后执行 `deploy.sh` |

如果多个应用中的鼠须管候选窗同时消失，先在系统输入菜单切到 ABC，再选回鼠须管，并执行 `deploy.sh`。若仍未恢复，注销并重新登录，让 macOS 重新建立输入法会话。

若 Fn 的输入源列表出现多个鼠须管图标，在“系统设置 → 键盘 → 文本输入 → 编辑”删除重复的“鼠须管简体”，只保留 ABC 和一条鼠须管简体。应同时核对系统界面与运行时输入源；偏好文件里的列表正常，并不代表运行时没有重复注册。不要通过直接重写 `AppleEnabledInputSources` 或反复启用输入源来去重。

Fn 由 macOS 的输入源切换服务处理，与 Rime 按键配置无关。若系统设置显示“更改输入法”但 Fn 完全无响应，可重新加载该服务（普通退出可能不会生效）：

```bash
killall -KILL TextInputSwitcher
launchctl kickstart "gui/$(id -u)/com.apple.TextInputSwitcher"
```

`install.sh` **不会升级已有的鼠须管**：发现程序后直接复用，仅在未安装时下载脚本锁定的 1.1.2。即使程序已经更新到更高版本，再运行脚本也不会降级。更换新电脑默认安装版本，需要同时修改脚本中的版本号和 SHA-256。

鼠须管内置自动检查更新功能，也可主动在菜单中检查；是否自动检查可受本机更新偏好设置影响。发布没有固定周期，例如 1.0.3 发布于 2025-01-23，1.1.0 和 1.1.1 发布于 2026-01-11，1.1.2 发布于 2026-01-13。一般按程序提示更新，或在 macOS 升级、出现兼容性问题时检查即可，无需频繁运行安装脚本。发布记录见 https://github.com/rime/squirrel/releases 。

程序更新与五笔码表更新分开处理：应用更新会保留本目录中的个人配置；此处随 yadm 保存的五笔码表不会自动跟随应用更新。`deploy.sh` 会离线校验雾凇快照、生成个人词典并编译本地配置，不下载程序或新码表。应用升级后如需重新加载配置，可再运行 `deploy.sh`。

## 专业词与增强拼音反查

普通输入仍为纯五笔 86，`z` + 拼音才使用拼音词库。个人词汇集中维护在 `professional.json`，按开发架构、运维发布、数据安全、区块链业务及人工智能工具分组。每个词只需填写逐字全拼（空格分隔、ü 写作 v）；该文件及生成词典都由 yadm 追踪。不使用独立 TSV 配置。

五笔词码按原始 `wubi86.dict.yaml` 的完整单字码生成：两字各取前两码，三字取前两字首码和末字前两码，四字及以上取前三字与末字首码。普通新增词权重为 1，避免主动抢占原有静态高频首选。`translator/user_dict` 显式保留 `wubi86`，继续使用原来的个人学习数据库。

为保持唯一候选自动上屏和原有补全首选，可能破坏这些行为的词先不加入普通五笔，仍全部加入 `z` 反查。`protected_codes` 记录真实引擎发现、但仅靠原始码表计数看不出的唯一候选或补全首选，例如 `tetl` → 航务、`slk` → 枷。字符集过滤会排除部分生僻字，补全顺序也不只取决于权重，因此维护时还需运行原生引擎测试。学习词库只保留在本机，不纳入 yadm、不在这些检查中读取。

反查使用固定版本的雾凇 `8105` 字表、`base` 基础词库及 `ext` 扩展词库，保留袖珍拼音作为补充。没有启用腾讯大词库、拼音混输或整句组句；内置 `uniquifier` 合并重复候选。能够在五笔词典中找到的词会显示五笔编码；仅供拼音反查的暂缓词、新词可能没有词级五笔注释，可逐字反查。暂缓清单见 `VOCABULARY_REPORT.md`。

日常添加词汇：

```bash
# 编辑 ~/.config/Rime/professional.json 后：
python3 ~/.config/Rime/manage_vocabulary.py build
python3 ~/.config/Rime/manage_vocabulary.py report
python3 -m unittest discover -s ~/.config/Rime/tests -v
~/.config/Rime/deploy.sh
yadm add ~/.config/Rime
```

反馈重码时记录「输入编码、想要的词、实际首选、是否影响自动上屏」。例如查看 `tetl`：

```bash
python3 ~/.config/Rime/manage_vocabulary.py report tetl
```

如确认接受某个暂缓词带来的自动上屏变化，将该词加入 `professional.json` 的 `allow_auto_select_changes`；如需另设四码，则使用 `code_overrides`。例外只针对指定词，不会批量放开其他重码。修改后重新生成、检查及部署。保留现有首选还是提高个人词优先级，应按实际使用反馈决定；本次没有批量提升权重。

雾凇更新与部署分开，必须显式指定完整提交 SHA：

```bash
git ls-remote https://github.com/iDvel/rime-ice.git refs/heads/main
python3 ~/.config/Rime/manage_vocabulary.py update-ice --revision <完整提交SHA>
python3 ~/.config/Rime/manage_vocabulary.py build
python3 -m unittest discover -s ~/.config/Rime/tests -v
~/.config/Rime/deploy.sh
yadm add ~/.config/Rime
```

`ice.lock.json` 记录来源、固定提交及每个文件的 SHA-256；词库快照和许可证一起纳入 yadm，新电脑恢复后无需再下载词库。更新时保留上游词库头部的来源说明。个人词生成检查只需要 Python 标准库，原生测试使用已安装鼠须管的 librime，在临时目录编译基线与扩展方案，不接触真实输入会话或本机学习数据。

## 简洁使用说明

候选横排显示，每页 5 项，隐藏上下页提示。候选文字使用 16 pt。

| 操作 | 按键 |
|---|---|
| 鼠须管五笔 / 系统 ABC 切换 | Fn、Control + 空格，或系统输入菜单 |
| Shift | 普通修饰键，不切换输入法 |
| 上一个 / 下一个候选 | ← / → |
| 上一页 | ↑ 或 `-` |
| 下一页 | ↓ 或 `=` |
| 确认当前候选 | 空格或回车 |
| 原样输出当前输入的英文，不切换输入法 | Shift + Enter |
| 直接选择当前页候选 | 数字 `1`～`5` |
| 取消当前输入 | Esc |
| 拼音查字及五笔编码 | `z` + 拼音，例如 `zni`、`znihao` |
| 中文模式输入半角 `@` | 直接按 `Shift + 2`（ABC 键盘布局） |

五笔模式不匹配普通拼音。忘记五笔编码时，输入 `zni` 可找到“你”，并在候选旁看到 `wq`、`wqi`、`wqiy` 等五笔编码；`znihao` 可找到“你好”，并查看它的五笔编码。左右键选字、空格或回车确认，Esc 取消查字。五笔候选确实只有一项时自动上屏，例如 `imya` → “测试”；存在多个候选时等待选字。中文默认半角模式下，`@` 直接输出半角符号，不再打开符号候选，便于聊天时提及他人。如需原样输出尚未确认的英文字母，使用 Shift + Enter；已自动上屏或确认的汉字不会还原成字母。

左右 Shift 都保留普通修饰键用途，不切换鼠须管内部模式。为避免误触，关闭了 `Ctrl + Shift + 数字`（包括对应符号键）的内部模式切换，以及 `Ctrl + 反引号`、`Ctrl + Shift + 反引号`、F4 的方案菜单快捷键。Caps Lock 由系统及现有键盘映射处理。

鼠须管新建五笔会话默认中文。`squirrel.custom.yaml` 清除上游按应用进入内部英文/Vim 模式的规则，仅保留浏览器的行内预编辑兼容设置。没有控制键临时英文、空闲自动恢复或专用 Lua 脚本。

### 应用默认输入源

KeyboardHolder 负责在应用启动、激活时选择实际系统输入源，使用以下标识：

- 鼠须管：`im.rime.inputmethod.Squirrel.Hans`
- 系统 ABC：`com.apple.keylayout.ABC`

| 启动时输入源 | 激活时输入源 | 应用 |
|---|---|---|
| ABC | ABC | Telegram、Postman、访达、日历、FlClash、IINA、KeyboardHolder、WezTerm |
| 鼠须管 | 鼠须管 | Lark、网易云音乐、微信、ChatGPT/Codex |
| ABC | 上次使用（`last`） | Chrome |
| 鼠须管 | 上次使用（`last`） | Sublime Text 4 |

应用规则已去除网易云音乐的重复记录，共 14 条。全局默认输入源、应用激活默认输入源和浏览器地址栏输入源均为 ABC；地址栏自动切换已启用。未单独设置的应用使用全局默认值。KeyboardHolder 需要保持运行，并开启登录时启动。

后续修改应用语言，在 KeyboardHolder 的应用规则中分别设置“启动时输入源”和“激活时输入源”。如果希望每次返回应用都恢复指定语言，请将激活时输入源设为鼠须管或 ABC；`last` 会记住上次输入源。

本机配置位置为 `~/Library/Preferences/cn.leaves.KeyboardHolder.plist`，偏好域为 `cn.leaves.KeyboardHolder`：

| 偏好键 | 用途 |
|---|---|
| `appDefault` | JSON 字符串；每条记录的 `appIdentifier`、`inputSourceId4Launch`、`inputSourceId4Active` 对应应用、启动输入源、激活输入源 |
| `defaultInputSourceId` | 全局默认输入源 |
| `appActiveDefaultInputId` | 应用激活默认输入源 |
| `browserAddressInputId` / `browserAddressSwitch` | 地址栏输入源及自动切换开关 |
| `startAtLogin` | 登录时启动 |

可用 `defaults read cn.leaves.KeyboardHolder` 查看；日常通过应用设置修改，避免运行时直接编辑 plist。此偏好文件属于本机应用数据，不随本目录的 yadm 配置恢复。

候选文字使用 16 pt，隐藏上下页提示。Fn 切换的是系统输入源，输入源提示由 macOS 或 KeyboardHolder 提供。已移除内部 `五/A` 名称、强制状态提示和强制选择鼠须管的自定义登录任务。

### 聊天时输入 @

按 **Shift + 2** 输出半角 `@`。五笔方案关闭了默认的邮箱识别：否则尚未确认的编码后输入 `@`（如 `a@`、`zni@`）会进入邮箱识别状态，字符仍留在输入法预编辑中，应用尚未收到已提交的 `@`。

关闭后，有中文候选时会提交当前高亮候选和 `@`；没有候选时提交原始字母和 `@`，例如 `channel@`。不自动添加空格。输入邮箱地址时请按 Fn 切到系统 ABC，避免邮箱前缀被当作五笔编码。

这项修正只使用 `wubi86.custom.yaml`，不使用 Lua。已用原生引擎验证字符提交；2026-11-13 在 Telegram 中手动验证“空输入框按 Shift + 2”和“输入 a、不按空格，再按 Shift + 2”，两种情况均立即显示提及列表。Lark 尚未单独验证；提及位置仍需符合应用自身的规则。

## 临时输入英文

在五笔模式下输入英文字母后，按 **Shift + Enter** 可原样输出当前尚未上屏的输入，并继续保持五笔模式；即使当前有中文候选也可使用。

例如输入 `helloworld`、`docker`、`configuration` 后按 Shift + Enter，会分别输出原始单词，不会带入预编辑中自动添加的拆分空格（如 `he ll o wo rld`）。原始输入中已有的空格会保留，不会一律删除空格。普通回车仍确认当前中文候选。

普通五笔字词按一至四码匹配，已关闭拆分编码自动造句以及无匹配时回退提交前一段的行为。输入到第五个字母仍无完整匹配时，会保留原始字母，不再拼成多个汉字；没有启用“四码顶字”。例如：

- 输入 `channel` 后按 Shift + Enter，输出 `channel`。
- 输入 `channel_` 时，下划线使当前无匹配的原始英文和半角 `_` 直接上屏，输出 `channel_`，不会变成汉字。
- 输入 `channel_name` 后按 Shift + Enter，输出 `channel_name`。

一至四码内真正唯一的五笔候选仍会自动上屏，例如 `imya` → “测试”。因此，如果某段英文前缀恰好是唯一五笔编码，仍可能在第五个字母之前上屏；已经上屏的内容不能通过后续字母或 Shift + Enter 撤回。长段英文使用系统 ABC。

此功能只处理仍在输入框中、尚未上屏的内容；已经自动上屏的汉字无法通过它还原。普通空格仍用于确认中文候选，不会把空格追加到英文缓冲区；输入含空格的英文句子、网址或代码时，按 Fn 切到系统 ABC。没有待确认输入时，Shift + Enter 继续交给当前应用处理。

## 符号与全半角

默认使用半角字符和中文标点，每次进入五笔方案时恢复这两个默认选项。

| 输入 | 输出 |
|---|---|
| `, . ? ! : ;` | `，。？！：；` |
| 双引号、单引号 | 交替输出 `“”`、`‘’` |
| `( )` | `（）` |
| `< >`（Shift + 逗号 / 句号） | 直接输出书名号 `《》` |
| `@ # $ % & * /`、反斜杠、`_ = + -` | 直接输出对应半角符号 |
| 方括号 `[]`、花括号 `{}`、竖线、反引号、`~` | 直接输出对应半角符号 |
| `^` | 中文省略号 `……` |

`$`、竖线、反引号、方括号、花括号和 `~` 直接输出，方便中文说明中夹带金额、路径、占位符或简短代码。

输入这些符号时，尚有五笔候选会先提交当前高亮候选，例如 `a&` 输出 `工&`；编码没有匹配时输出原始字母，例如 `channel@` 输出 `channel@`。候选菜单打开时，`-`、`=` 用于上一页、下一页；没有候选时输出符号。逗号和句号负责输入中文 `，`、`。`，已有候选时先提交当前候选。组字中的分号和单引号还参与编码分隔及拼音反查。

由于 `/` 直接上屏，不再通过 `/fh` 等斜杠前缀输入符号候选。英文、网址和整段代码使用系统 ABC 输入，包含 `; ' ( ) < > ^` 的精确代码符号也在 ABC 下输入。

## 修改与重新部署

| 文件 | 用途 |
|---|---|
| `default.custom.yaml` | 禁用 Shift 内部模式切换、关闭多余模式切换键、保留编辑和 -/= 翻页 |
| `wubi86.custom.yaml` | 五笔输入、全半角及标点、唯一候选自动上屏、回车选字、Shift + Enter 原样输出英文和方向键操作 |
| `squirrel.custom.yaml` | 清除旧应用内部英文规则，保留浏览器兼容设置、候选横排及字号 |
| `install.sh` | 安装与注册鼠须管、链接配置并部署 |
| `wubi86.*.yaml` | 官方五笔 86 方案和码表 |
| `pinyin_simp.schema.yaml`、`pinyin_simp.dict.yaml` | 原始袖珍拼音方案和码表，作为反查兼容基线 |
| `pinyin_simp.custom.yaml`、`wubi86_lookup.dict.yaml` | 为 `z` 反查编译增强词典与拼音棱镜，不增加可切换方案 |
| `professional.json` | 唯一的个人专业词编辑入口，含拼音、人工编码覆盖及唯一候选保护项 |
| `manage_vocabulary.py` | 个人词生成、重码报告、快照校验及显式雾凇更新 |
| `wubi86_extended.dict.yaml` | 组合原始五笔码表与个人专业词，保留上游编码规则 |
| `wubi86_personal.dict.yaml`、`wubi86_personal_pinyin.dict.yaml` | 自动生成的五笔与拼音词条，不直接编辑 |
| `VOCABULARY_REPORT.md` | 已接入五笔、暂缓接入及原有词的检查报告 |
| `cn_dicts/`、`ice.lock.json` | 雾凇词库的固定版本快照与校验信息 |
| `tests/` | 生成、重码保护、快照及原生输入行为检查 |

修改配置后执行：

```bash
~/.config/Rime/deploy.sh
```

也可在鼠须管菜单选择“重新部署”。原始码表和方案保持上游内容，个人调整写在 `*.custom.yaml` 中。

加入 yadm 暂存区（不提交）：

```bash
yadm add ~/.config/Rime
```

## 上游来源

- 鼠须管：https://github.com/rime/squirrel/releases/tag/1.1.2
- 五笔方案和码表：https://github.com/rime/rime-wubi ，提交 `152a0d3f3efe40cae216d1e3b338242446848d07`。
- 拼音反查依赖：https://github.com/rime/rime-pinyin-simp ，提交 `0c6861ef7420ee780270ca6d993d18d4101049d0`。
- 增强拼音词库：https://github.com/iDvel/rime-ice ，确切版本及 SHA-256 见 `ice.lock.json`；GPL-3.0 许可证随 yadm 保存于 `licenses/rime-ice-LICENSE`，词库各自的原始来源保留在文件头部。
- 本机上游许可证保存在 `licenses/`，这两个许可证文件由 `.gitignore` 排除，不随 yadm 恢复；通用配置、符号和笔画反查依赖使用鼠须管应用自带的 `Contents/SharedSupport`。
