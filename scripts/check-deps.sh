#!/usr/bin/env bash
# Report which tools the skills need and which are present. Installs nothing.
c() { if command -v "$1" >/dev/null 2>&1; then printf "  ok      %-14s %s\n" "$1" "$($1 ${3:---version} 2>&1 | head -1 | cut -c1-60)"; else printf "  MISSING %-14s needed by: %s\n" "$1" "$2"; fi; }
p() { if python3 -c "import $1" 2>/dev/null; then printf "  ok      py:%-11s\n" "$1"; else printf "  MISSING py:%-11s needed by: %s (pip install %s)\n" "$1" "$2" "${3:-$1}"; fi; }
echo "Core"
c python3 "all scripts"; c node "graphics, web, PDF, motion"; c ffmpeg "video-edit, audio-post, captions, blender-3d" -version; c git "everything"
echo "Python packages"
p yaml "ads, social, business-ops, analytics" pyyaml; p jinja2 "analytics-report, business-ops, lead-gen"; p PIL "brand-kit, social-graphics" pillow
p numpy "audio-post beats, brand-kit"; p requests "social-publishing, lead-gen, seo-audit"; p bs4 "seo-audit, lead-gen" beautifulsoup4; p lxml "seo-audit, lead-gen"
p matplotlib "analytics-report"; p pandas "analytics-report"
p faster_whisper "captions (transcription; optional)" faster-whisper; p bpy "blender-3d (or install Blender)" "bpy  (needs Python 3.11)"
echo "Node"
node -e "require('playwright')" 2>/dev/null && echo "  ok      playwright" || echo "  MISSING playwright   needed by: social-graphics, web-qa, PDFs (npm i -g playwright && npx playwright install chromium)"
echo "Optional CLIs"
c blender "blender-3d (desktop / MCP)"; c wrangler "cloudflare-deploy (or npx wrangler)"; c whisper-cli "captions (whisper.cpp)"; c uvx "MCP servers (uv)"
