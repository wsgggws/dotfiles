# zsh 补全和 tmux 窗口选择器共用同一套 fzf 主题。
source "$HOME/.config/fzf/theme.sh"

# Shared fzf layout; select a theme in ~/.config/fzf/theme.sh.
export FZF_DEFAULT_OPTS="
  --height=95%
  --layout=reverse
  --border=rounded
  --border-label=' $FZF_THEME_NAME · Files '
  --preview-label=' Preview · Ctrl-/ toggle '
  --preview-window='right:62%:nowrap:border-left'
  --bind 'ctrl-/:toggle-preview'
  --highlight-line
  --pointer='▶'
  --info=inline-right
  --preview '$FZF_THEME_PREVIEW_CMD {}'
  --color='$FZF_THEME_COLOR'
"
export FZF_DEFAULT_COMMAND='fd --type f --strip-cwd-prefix --hidden --follow --exclude .git'
export FZF_CTRL_T_OPTS="
  --preview '$FZF_THEME_PREVIEW_CMD {}'"

export FZF_CTRL_R_OPTS="
  --preview 'echo {}' --preview-window up:3:hidden:wrap
  --bind 'ctrl-/:toggle-preview'
  --bind 'ctrl-y:execute-silent(echo -n {2..} | pbcopy)+abort'
  --color header:italic
  --header 'Press CTRL-Y to copy command into clipboard'"

# 常规补全用 fzf 内置遍历；编辑器补全由 functions/fzf.zsh 设置文本候选命令，
# 交给 fzf 自行启动和取消，避免外部管道在 HOME 扫描时阻塞 Esc。
# 清理已有 shell 中的旧生成器；文件补全仍只显示文件，并包含隐藏文件。
unfunction _fzf_compgen_path _fzf_compgen_dir 2>/dev/null
export FZF_COMPLETION_PATH_OPTS='--walker=file,hidden,follow --walker-skip=.git,node_modules,.cache,.Trash'
export FZF_COMPLETION_DIR_OPTS='--walker=dir,hidden,follow --walker-skip=.git,node_modules,.cache,.Trash'
