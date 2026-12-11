#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
rm -f logs/service-check.log
sleep 120 &
sleep_pid=$!
sleep 1
./scripts/check_service.sh sleep logs/service-check.log || true
./scripts/check_service.sh postgres logs/service-check.log || true
kill "$sleep_pid" >/dev/null 2>&1 || true
echo "---LOG---"
cat logs/service-check.log
