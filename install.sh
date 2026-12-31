#!/bin/sh
set -eu
src=$(cd "$(dirname "$0")" && pwd)/claude-carry
dir=${PREFIX:-$HOME/.local}/bin
mkdir -p "$dir"
install -m 755 "$src" "$dir/claude-carry"
echo "Installed $dir/claude-carry"
case ":$PATH:" in
  *":$dir:"*) ;;
  *) echo "Add $dir to your PATH to run it by name." ;;
esac
