#!/usr/bin/env bash
# Install the Studio skills for Claude Code by symlinking (default) or copying them.
#   bash scripts/install.sh            -> ~/.claude/skills (all projects)
#   bash scripts/install.sh --project /path/to/project   -> <project>/.claude/skills
#   add --copy to copy instead of symlink
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); DEST="$HOME/.claude/skills"; MODE=link
while [[ $# -gt 0 ]]; do case $1 in --project) DEST="$2/.claude/skills"; shift 2;; --copy) MODE=copy; shift;; *) echo "unknown $1"; exit 1;; esac; done
mkdir -p "$DEST"
for d in "$ROOT"/skills/*/ "$ROOT"/third_party/skills/*/; do n=$(basename "$d"); t="$DEST/$n"
  if [[ -e "$t" && ! -L "$t" ]]; then echo "skip $n (exists, not ours)"; continue; fi
  rm -f "$t"; if [[ $MODE == copy ]]; then cp -r "$d" "$t"; else ln -s "$d" "$t"; fi; echo "installed $n"
done
echo "Done. Check tools with: bash $ROOT/scripts/check-deps.sh"
