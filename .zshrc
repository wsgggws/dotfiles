# 入口只描述加载顺序；变量、别名、函数和交互设置分别维护。
source "$HOME/.zsh/env.zsh"
[[ -r "$HOME/.zsh/secret.env" ]] && source "$HOME/.zsh/secret.env"
[[ -r "$HOME/.zsh/local.env" ]] && source "$HOME/.zsh/local.env"

source "$HOME/.zsh/config/completion.zsh"
source "$HOME/.zsh/config/history.zsh"

# 函数先加载，别名随后加载，避免别名展开影响函数定义。
for module in "$HOME"/.zsh/functions/*.zsh(N); do
  source "$module" || print -u2 -- "[zsh] 加载失败：$module"
done
unset module
source "$HOME/.zsh/aliases.zsh"

source "$HOME/.zsh/config/keybindings.zsh"
source "$HOME/.zsh/config/fzf.zsh"
source "$HOME/.zsh/config/integrations.zsh"

# 新机器默认不启用本机代理，避免代理服务尚未安装时断网。
[[ ${ZSH_AUTO_PROXY:-0} == 1 ]] && proxy_enable
true

export PATH="$HOME/.local/bin:$PATH"

# Mole shell completion
if output="$(mole completion zsh 2>/dev/null)"; then eval "$output"; fi

source /opt/homebrew/etc/profile.d/wezterm.sh
