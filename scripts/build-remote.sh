#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${REMOTE:?Set REMOTE to the SSH host that runs the build}"
RDIR="${RDIR:-/tmp/hcip-epub-build}"
PYTHON="${PYTHON:-python3}"

rsync -az --delete --exclude dist --exclude '.git' "$ROOT/" "$REMOTE:$RDIR/"
ssh "$REMOTE" "cd '$RDIR' && '$PYTHON' build/build.py && '$PYTHON' build/validate.py"
mkdir -p "$ROOT/dist"
rsync -az "$REMOTE:$RDIR/dist/" "$ROOT/dist/"
echo "Remote build done; artifacts synced to $ROOT/dist"
