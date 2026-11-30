#!/bin/bash
# Install only this yadm repository's hook; pre-commit preserves existing hooks.
set -euo pipefail

command -v pre-commit >/dev/null || {
  echo '缺少 pre-commit；请先执行 brewsync 或 brew install pre-commit。' >&2
  exit 1
}
repository=$(yadm rev-parse --show-toplevel)
cd "$repository"
exec yadm enter pre-commit install --config .config/yadm/pre-commit-config.yaml
