#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
for root in "$HOME/.claude/skills" "$HOME/.agents/skills"; do
  mkdir -p "$root"
  for file in */SKILL.md; do
    name=${file%/*}
    target="$root/$name"
    if [[ "$target" -ef "$name" ]]; then continue; fi
    ln -sT "$PWD/$name" "$target"
  done
done
