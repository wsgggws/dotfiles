# 静态别名集中维护；带参数或流程控制的命令放在 functions/。

# Homebrew
alias brewbackup='brew bundle dump --force --file="$HOME/.config/brew/Brewfile"'
alias brewsync='bash "$HOME/.config/brew/brewsync.sh"'

# 编辑器
alias vi=nvim
alias vim=nvim
alias ve='nvim ~/.zsh/aliases.zsh'
alias vz='nvim ~/.zshrc'
alias vr='nvim ./README.md'
alias vs='nvim ~/.config/starship.toml'
alias vt='vi "$(mktemp /tmp/vt.XXXXXX)"'
alias vc='nvim ~/.wezterm.lua'

# 文件操作
alias rm=trash
alias ls='eza --icons=auto'
alias ll='eza -al --icons=auto'
alias lt='eza --tree --level=2 --icons=auto'
alias duh='du -sh *'

# Git
alias g=git
alias ga='git add'
alias gcb='git checkout -b'
alias gst='git status'
alias gd='git diff'
alias gc='git commit'
alias gp='git push'
alias gl='git pull'
alias gbD='git branch --delete --force'
alias glg='git log --oneline --graph --decorate'
alias gv='lazygit log'

# 进程与端口
alias psa='ps aux | grep'
alias k9='kill -9'
alias ports='lsof -iTCP -sTCP:LISTEN -n -P'

# 重载配置
alias src='source ~/.zshrc'

# 模糊搜索
alias f='fzf --bind "enter:become(nvim {})"'

alias macsync='bash "$HOME/.config/yadm/install.sh"'
