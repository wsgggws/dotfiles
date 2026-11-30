# FlClash 节点故障切换

适用于 macOS 上的 FlClash。监控「节点选择」组里的当前节点。延迟在 600 ms 以内时继续使用。连续两次延迟超过 600 ms 或超时后，脚本最多并行检测 6 个候选，并在有更快的候选时切换。与最快节点相差 50 ms 以内时，按香港、日本、其他地区排序。若最快候选在 600 ms 以内，也只在该延迟范围内应用地区优先。脚本从本机配置读取控制器地址和密钥，通过 `127.0.0.1` 调用 FlClash。订阅更新仍使用 FlClash 的设置。

## 安装

在其他已配置 yadm 的 Mac 上，等提交同步到远端后，先运行 `yadm pull --ff-only`。然后在 macOS 图形会话的终端运行以下命令，一次完成安装和启动。

```sh
"$HOME/.config/flclash-failover/service" install
```

启动 FlClash，在「代理 → 节点选择」里选一个具体节点作为起点。脚本适用于配置中直接列出节点的 `select` 策略组。可以用 macOS 自带的 Ruby 做一次只读预览。

```sh
/usr/bin/ruby "$HOME/.config/flclash-failover/flclash-failover.rb"
```

## 后台管理

已安装的 LaunchAgent 在登录 macOS 后自动运行。控制器离线时每 5 秒重试连接，日志在进入等待时记录一次。FlClash 上线后每 120 秒开始一轮检测，每轮结果都会写入日志。检测超过 120 秒时，下一轮等当前轮完成。终端可以关闭。

命令都通过同一个 yadm 管理的脚本运行。

```sh
"$HOME/.config/flclash-failover/service" status     # 查看后台服务状态
"$HOME/.config/flclash-failover/service" logs       # 看最近 20 行日志
"$HOME/.config/flclash-failover/service" follow     # 实时追踪日志，按 Ctrl+C 退出
"$HOME/.config/flclash-failover/service" stop       # 暂停到下次启动或登录
"$HOME/.config/flclash-failover/service" start      # 启动已安装的服务
"$HOME/.config/flclash-failover/service" restart    # 重新启动服务
```

通过 yadm 更新 Ruby 脚本后，运行 `restart` 让当前服务载入新版本。更新 LaunchAgent 配置后，重跑 `install` 即可更新并载入。

## 前台使用

如需立即测速并更新主组节点，可在 Alfred 输入 `ff re` 并回车，或运行脚本的 `--refresh`。结果写入后台使用的同一份日志。
输入 `ff jp` 或 `ff hk` 分别重新测速日本或香港候选，选择该地区最快的可用节点。终端对应的参数是 `--refresh jp` 和 `--refresh hk`。该地区全部超时时保留当前选择。

`ff log` 显示最近一次切换，并通过脚本的 `--status` 查询当前生效节点并测速。

在终端启动监控。每隔约 120 秒开始一轮检测。按 `Ctrl+C` 停止监控。运行期间保持 FlClash 和终端开启。

```sh
/usr/bin/ruby "$HOME/.config/flclash-failover/flclash-failover.rb" --watch
```

地区按节点名称识别。检测地址为 `https://www.gstatic.com/generate_204`。如需调整组名、间隔、延迟阈值、地区优先范围或检测地址，可以修改脚本顶部的常量，然后重新启动监控。

如果脚本提示选择具体节点，请在 FlClash 中确认「节点选择」当前指向一个节点。FlClash 重载配置时可能恢复应用保存的选择，脚本在下一轮读取实际生效的节点。

## 卸载

前台运行时按 `Ctrl+C`。以下命令停止后台服务并移除 LaunchAgent 的安装副本，保留 yadm 文件和日志。

```sh
"$HOME/.config/flclash-failover/service" uninstall
```

若还要从本机和 yadm 仓库移除脚本、说明和 LaunchAgent 配置，执行以下命令。

```sh
cd "$HOME"
yadm rm -r -- .config/flclash-failover/
yadm commit --only -m "Remove FlClash failover" -- .config/flclash-failover/
```

停止监控后，可以在 FlClash 的「代理 → 节点选择」里恢复自己的选择。
