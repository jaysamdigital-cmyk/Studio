#!/usr/bin/env bash
# Build and deploy a static site (Astro/Vite/plain) to Cloudflare Pages.
# Usage: deploy_pages.sh <site-dir> <pages-project-name> [--branch preview]
# Needs: CLOUDFLARE_API_TOKEN (Pages:Edit) and CLOUDFLARE_ACCOUNT_ID in the environment (never in git).
set -euo pipefail
DIR="$1"; PROJECT="$2"; shift 2
BRANCH="main"; [ "${1:-}" = "--branch" ] && BRANCH="$2"
: "${CLOUDFLARE_API_TOKEN:?Set CLOUDFLARE_API_TOKEN (Cloudflare dashboard > My Profile > API Tokens, template 'Edit Cloudflare Workers' or a custom Pages:Edit token)}"
: "${CLOUDFLARE_ACCOUNT_ID:?Set CLOUDFLARE_ACCOUNT_ID (dashboard URL or Workers & Pages overview)}"
cd "$DIR"
[ -d node_modules ] || npm ci --no-audit --no-fund
npm run build
OUT=dist; [ -d "$OUT" ] || OUT=build; [ -d "$OUT" ] || OUT=out
npx wrangler pages project list | grep -q "^│ $PROJECT " || npx wrangler pages project create "$PROJECT" --production-branch main
npx wrangler pages deploy "$OUT" --project-name "$PROJECT" --branch "$BRANCH" --commit-dirty=true
echo "Deployed. Production: https://$PROJECT.pages.dev  (branch '$BRANCH'; non-main branches get preview URLs)"
