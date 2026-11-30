# 打开一个临时 Python 文件。
unalias vp 2>/dev/null
vp() {
  local tmp py
  tmp=$(mktemp /tmp/vp.XXXXXX) || return
  py="${tmp}.py"
  mv -- "$tmp" "$py" || return
  "${EDITOR:-vi}" "$py"
}
