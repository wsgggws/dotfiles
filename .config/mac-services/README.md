# 本机 macOS 后台服务

2026-11-30 核对了用户和系统的 LaunchAgent、LaunchDaemon、Homebrew 服务及用户 crontab。本机的自维护 LaunchAgent 是 FlClash 故障切换。Homebrew 服务列表和用户 crontab 均为空。OrbStack 和 RestFlow 作为 Homebrew cask 安装，已列入 yadm 跟踪的 `~/.config/brew/Brewfile`。

## FlClash 故障切换

```sh
"$HOME/.config/flclash-failover/service" install
"$HOME/.config/flclash-failover/service" status
"$HOME/.config/flclash-failover/service" logs
"$HOME/.config/flclash-failover/service" uninstall
```

完整用法见 [FlClash 故障切换 README](../flclash-failover/README.md)。

## OrbStack

```sh
brew install --cask orbstack
orbctl status
tail -n 20 "$HOME/.orbstack/log/vmgr.log"
brew uninstall --cask orbstack
```

`orbctl start` 和 `orbctl stop` 分别启动和停止 OrbStack。[OrbStack CLI 文档](https://docs.orbstack.dev/machines/commands)

## RestFlow

```sh
brew install --cask wsgggws/restflow/restflow
pgrep -x RestFlow
brew uninstall --cask restflow
```

菜单栏的「开机启动」管理登录项。排查时可在 macOS「控制台」按进程名 `RestFlow` 查看日志。[RestFlow 项目](https://github.com/wsgggws/RestFlow)

## OpenVPN Connect

安装使用官方 macOS 安装包。在应用中查看隧道连接状态。以下命令分别检查后台进程、查看日志和打开自带卸载器。[OpenVPN 安装说明](https://openvpn.net/connect-docs/macos-installation-guide/)

```sh
launchctl print system/org.openvpn.client
launchctl print system/org.openvpn.helper
tail -n 20 "$HOME/Library/Application Support/OpenVPN Connect/log/ovpn.log"
open "/Applications/OpenVPN Connect/Uninstall OpenVPN Connect.app"
```

## Karabiner-Elements

安装使用官网提供的安装包。可在设置的 Log 页面查看日志，在 Uninstall 页面启动自带卸载器。[Karabiner-Elements 手册](https://karabiner-elements.pqrs.org/docs/manual/) · [卸载说明](https://karabiner-elements.pqrs.org/docs/manual/operation/uninstall/)

```sh
launchctl print "gui/$(id -u)/org.pqrs.service.agent.Karabiner-Core-Service-v3"
tail -n 20 "$HOME/.local/share/karabiner/log/console_user_server.log"
```

## 更新器和应用登录项

Google 更新器在用户的 `~/Library/LaunchAgents`。OneDrive 更新器和 Microsoft 授权助手在 `/Library/LaunchAgents` 或 `/Library/LaunchDaemons`。这些入口随相应应用管理。应用的登录项可在「系统设置 → 通用 → 登录项与扩展」查看。
