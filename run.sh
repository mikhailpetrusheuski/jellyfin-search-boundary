#!/usr/bin/env bash
# Runs the whole evaluation. Needs only Docker. Each variant gets a fresh server.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results
docker compose build
for variant in ${@:-sample nocheck external bounded pluginfix}; do
  docker compose down -v >/dev/null 2>&1
  VARIANT=$variant docker compose run --rm eval

  # Restart the server once and see which search providers it still registers.
  docker compose restart jellyfin >/dev/null 2>&1
  docker compose exec -T jellyfin sh -c 'for i in $(seq 90); do curl -sf http://localhost:8096/health | grep -q Healthy && break; sleep 2; done'
  line=$(docker compose logs jellyfin 2>&1 | grep 'SearchManager: Registered' | tail -1 | sed 's/.*SearchManager: //')
  echo "$variant, tag ${JELLYFIN_TAG:-12.4}, after restart: $line" | tee "results/$variant-${JELLYFIN_TAG:-12.4}-restart.txt"
done
docker compose down -v >/dev/null 2>&1
