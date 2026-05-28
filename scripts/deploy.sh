#!/usr/bin/env bash
# NewsRader deploy script - Deploy output to GitHub Pages
# Usage: ./scripts/deploy.sh
# This deploys the generated HTML/MD files to a gh-pages branch

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
OUTPUT_DIR="$PROJECT_DIR/data/output"
LOG_PREFIX="[$(date '+%Y-%m-%d %H:%M:%S')]"

echo "$LOG_PREFIX Deploying NewsRader to GitHub Pages..."

cd "$PROJECT_DIR"

# Check if output exists
if [ ! -d "$OUTPUT_DIR" ]; then
    echo "$LOG_PREFIX Error: Output directory not found. Run daily-run.sh first."
    exit 1
fi

# Create a temporary worktree for gh-pages
TMPDIR=$(mktemp -d)
trap "rm -rf $TMPDIR" EXIT

# Fetch or create gh-pages branch
echo "$LOG_PREFIX Setting up gh-pages branch..."
git fetch origin gh-pages 2>/dev/null || {
    echo "$LOG_PREFIX Creating new gh-pages branch..."
    git checkout --orphan gh-pages
    git rm -rf --cached . 2>/dev/null || true
}

git worktree add "$TMPDIR" gh-pages 2>/dev/null || {
    echo "$LOG_PREFIX Using existing worktree..."
}

# Copy output files to worktree
echo "$LOG_PREFIX Copying output files..."
cp -r "$OUTPUT_DIR"/* "$TMPDIR/"

# Commit and push
cd "$TMPDIR"
git add -A

COMMIT_MSG="Daily Summary: $(date '+%Y-%m-%d')"

if git diff --staged --quiet; then
    echo "$LOG_PREFIX No changes to deploy."
else
    echo "$LOG_PREFIX Committing changes..."
    git commit -m "$COMMIT_MSG"
    git push origin gh-pages
    echo "$LOG_PREFIX Successfully deployed to GitHub Pages!"
fi

cd "$PROJECT_DIR"
git worktree remove "$TMPDIR" 2>/dev/null || true

echo "$LOG_PREFIX Done."
