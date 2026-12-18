#!/bin/sh
# Copy the cron engine from cron-mcp (same code as https://cron.unitwakes.dev). Run before a release.
set -e
for f in gha cron explain utc convert dialect; do cp ../cron-mcp/src/$f.js src/$f.js; done
echo synced
