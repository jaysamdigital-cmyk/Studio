#!/usr/bin/env bash
# Prints the command prefix to run a Blender python script headless.
# Usage: B=$(find_blender.sh); $B script.py [--] args
if command -v blender >/dev/null 2>&1; then echo "blender -b --python-exit-code 1 -P"; exit 0; fi
for py in "${BPY_PYTHON:-}" "$HOME/.venvs/bpy/bin/python" "/opt/bpy/bin/python"; do
  [ -n "$py" ] && [ -x "$py" ] && "$py" -c "import bpy" 2>/dev/null && { echo "$py"; exit 0; }
done
echo "Blender not found. Install Blender desktop, or: uv venv -p 3.11 ~/.venvs/bpy && VIRTUAL_ENV=~/.venvs/bpy uv pip install bpy" >&2
exit 1
