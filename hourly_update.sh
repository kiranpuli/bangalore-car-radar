#!/bin/zsh
set -e
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export HOME="/Users/kiran"
export USER="kiran"

REPO_DIR="/Users/kiran/workplace/spinny_monitor"
cd "$REPO_DIR"

# Skip automated run cleanly if developer code edits are in progress
if [[ -n $(git status --porcelain build_ui.py seo_export.py rto_utils.py spinny_checker.py documentation.html) ]]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Skipping hourly sync: uncommitted code edits present."
    exit 0
fi

# Clean up any interrupted rebase or conflict state before starting
if [ -d ".git/rebase-merge" ] || [ -d ".git/rebase-apply" ]; then
    git rebase --abort 2>/dev/null || rm -rf .git/rebase-merge .git/rebase-apply
fi

git fetch origin main 2>/dev/null || true
if ! git rebase origin/main 2>/dev/null; then
    git rebase --abort 2>/dev/null || true
    git reset --hard origin/main 2>/dev/null || true
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Starting hourly car monitor sweep (Bangalore + Hyderabad)..."
/opt/homebrew/anaconda3/bin/python3 spinny_checker.py --city all --max-price 0

if [[ -n $(git status --porcelain clean_bangalore_cars.json deals.html index.html truwo_rto_cache.json robots.txt sitemap.xml llms.txt llms-full.txt opensearch.xml api/) ]]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Changes detected. Committing and pushing to website..."
    git add clean_bangalore_cars.json deals.html index.html latest_alerts.json truwo_rto_cache.json robots.txt sitemap.xml llms.txt llms-full.txt opensearch.xml api/stats.json api/top-deals.json api/cars.json
    git commit -m "chore(auto): hourly deals sync [$(date '+%Y-%m-%d %H:%M')]"
    git pull --rebase origin main 2>/dev/null || true
    git push origin main
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Successfully published to website."
else
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] No inventory changes."
fi
