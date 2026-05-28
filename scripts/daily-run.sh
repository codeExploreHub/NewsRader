#!/usr/bin/env bash
# NewsRader daily run script for Linux/Mac/WSL
# Usage: ./scripts/daily-run.sh
# Cron:  0 8 * * * /path/to/newsrader/scripts/daily-run.sh >> /path/to/newsrader/logs/cron.log 2>&1

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LOG_PREFIX="[$(date '+%Y-%m-%d %H:%M:%S')]"

cd "$PROJECT_DIR"

echo "$LOG_PREFIX Starting NewsRader daily run..."

# 1. Pull latest code
echo "$LOG_PREFIX Pulling latest code from git..."
git pull --quiet origin main || echo "$LOG_PREFIX Warning: git pull failed or not a git repository"

# 2. Install/update dependencies
echo "$LOG_PREFIX Installing dependencies..."
if [ -f "requirements.txt" ]; then
    python -m pip install --quiet -r requirements.txt
fi

# 3. Run NewsRader
echo "$LOG_PREFIX Running NewsRader (last 24 hours)..."
python run.py --hours 24 --language bilingual

# 4. Optional: Deploy to hosting (uncomment if needed)
# echo "$LOG_PREFIX Deploying to hosting..."
# "$SCRIPT_DIR/deploy.sh"

echo "$LOG_PREFIX NewsRader daily run completed successfully!"
echo "$LOG_PREFIX Output saved to: $PROJECT_DIR/data/output/"
echo "$LOG_PREFIX Done."
