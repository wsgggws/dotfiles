# fzf 根据命令选择预览方式。
typeset -g _FZF_EDITOR_FILES_SCRIPT="${${(%):-%x}:A:h:h}/scripts/fzf_editor_files.py"

_fzf_comprun() {
  local command=$1
  shift

  case "${command:t}" in
  vi | vim | nvim | view | vimdiff | nvimdiff)
    local root=. skipped='.git,node_modules,.cache,.Trash' option
    for option in "$@"; do
      case "$option" in
      --walker-root=*) root=${option#*=} ;;
      --walker-skip=*) skipped=${option#*=} ;;
      esac
    done
    # fzf launches and cancels its own producer. An external producer piped into
    # fzf would leave completion waiting for it after Esc in a large directory.
    FZF_DEFAULT_COMMAND="exec python3 -u ${(q)_FZF_EDITOR_FILES_SCRIPT} ${(q)root} --skip ${(q)skipped}" \
      fzf --preview "$FZF_THEME_PREVIEW_CMD {}" "$@"
    ;;
  cd) fzf --preview 'tree -C {} | head -200' "$@" ;;
  export | unset) fzf --preview "eval 'echo \$'{}" "$@" ;;
  ssh) fzf --preview 'dig {}' "$@" ;;
  *) fzf --preview "$FZF_THEME_PREVIEW_CMD {}" "$@" ;;
  esac
}
