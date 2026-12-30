#!/bin/sh
# From the repository root. Requires Docker and a locally built image.
set -eu
for provider in RAILWAY_PUBLIC_DOMAIN=bot.up.railway.app RENDER_EXTERNAL_URL=https://bot.onrender.com; do
    for flag in 1 0; do
        docker run --rm --network none -i -e "$provider" -e PORT=8123 -e WEBSITE_ENABLED="$flag" \
            -e BOT_TOKEN=12345:offline_only -e ADMIN_WEB_PASSWORD=offline_only \
            -e SUPABASE_URL=https://example.invalid -e SUPABASE_KEY=offline_only \
            "${1:-vouchlane:test}" python - < tests/hosting.py
    done
done
