#!/bin/bash
# One publishing run on a fresh Claude cloud machine. Buffer is the memory: see social/AUTOMATION.md.
# Usage: deploy/cloud/daily.sh [--dry-run]
set -euo pipefail
cd "$(dirname "$0")/../.."
command -v ffmpeg >/dev/null || { apt-get update -qq && apt-get install -y -qq ffmpeg; } >/dev/null
[ -d node_modules ] || npm ci --no-audit --no-fund --loglevel=error
# the cloud environment adds the real key to requests by itself; the program only needs to see that one is meant
export BUFFER_API_KEY="${BUFFER_API_KEY:-proxy-injected}"
npm run -s auto -- run --no-produce "$@" 2>&1 | grep -vE "memory|docker"
npm run -s auto -- status
