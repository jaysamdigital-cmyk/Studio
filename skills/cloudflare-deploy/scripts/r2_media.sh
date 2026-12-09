#!/usr/bin/env bash
# R2 media library helpers via wrangler (bucket defaults to agency-media).
#   r2_media.sh create                         create the bucket
#   r2_media.sh put <file> <key>               upload (e.g. clients/acme/2026-12/launch_v3.mp4)
#   r2_media.sh get <key> <file>               download
#   r2_media.sh rm <key>                       delete
#   r2_media.sh sync <dir> <prefix>            upload every file in a folder under a prefix
# Large files (>300 MB) or bulk sync: use rclone with R2 S3 credentials (see SKILL.md).
set -euo pipefail
B="${R2_BUCKET:-agency-media}"
case "$1" in
  create) npx wrangler r2 bucket create "$B" ;;
  put) npx wrangler r2 object put "$B/$3" --file "$2" --remote ;;
  get) npx wrangler r2 object get "$B/$2" --file "$3" --remote ;;
  rm) npx wrangler r2 object delete "$B/$2" --remote ;;
  sync) find "$2" -type f | while read -r f; do rel="${f#$2/}"; npx wrangler r2 object put "$B/$3/$rel" --file "$f" --remote; done ;;
  *) sed -n '2,9p' "$0"; exit 1 ;;
esac
