#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
dir=${PREFIX:-$HOME/.local}/bin
mkdir -p "$dir"
install -m 755 "$here/claude-carry" "$dir/claude-carry"
echo "Installed $dir/claude-carry"
if [ "${1:-}" = "--skill" ]; then
  skill=${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/claude-carry
  mkdir -p "$skill"
  install -m 644 "$here/skills/claude-carry/SKILL.md" "$skill/SKILL.md"
  echo "Installed the Claude skill in $skill"
else
  echo "Run ./install.sh --skill to let Claude use it when you ask."
fi
case ":$PATH:" in
  *":$dir:"*) ;;
  *) echo "Add $dir to your PATH to run it by name." ;;
esac
