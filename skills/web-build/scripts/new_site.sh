#!/usr/bin/env bash
# Scaffold a client site from the starter. Usage: new_site.sh <dest-dir> [brand.json]
set -euo pipefail
SRC="$(cd "$(dirname "$0")/../template" && pwd)"; DEST="$1"
[ -e "$DEST" ] && { echo "$DEST exists; not overwriting"; exit 1; }
mkdir -p "$DEST"
tar -C "$SRC" --exclude node_modules --exclude dist --exclude .astro --exclude .wrangler -cf - . | tar -C "$DEST" -xf -
if [ -n "${2:-}" ]; then
  python3 "$SRC/../../brand-kit/scripts/brandkit.py" export "$2" --outdir "$DEST/.brand" >/dev/null
  { echo "/* Generated from $2 */"; echo ":root {"; grep -E "^ *--color|^ *--font|radius" "$DEST/.brand/brand.css"; echo "}"; } > "$DEST/src/styles/brand.css"
  rm -rf "$DEST/.brand"
fi
echo "Created $DEST. Next: edit src/site.json, replace public/hero.jpg, og.png, favicons; then: cd $DEST && npm install && npm run dev"
