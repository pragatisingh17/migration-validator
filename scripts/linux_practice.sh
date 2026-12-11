#!/usr/bin/env bash
set -u
ROOT="/mnt/c/Users/PRAGATI SINGH/migration-validator"
LOG="$ROOT/logs/linux-practice.log"
{
  echo "=== cd and ls ==="
  cd "$ROOT"
  pwd
  ls
  cd scripts
  pwd
  ls
  cd "$ROOT"
  echo "=== grep ==="
  grep -n "sign_off" README.md | head
  echo "=== find ==="
  find . -name "*.sh" -not -path "./.venv/*"
  echo "=== chmod ==="
  chmod u+x scripts/check_service.sh scripts/record_service_log.sh
  ls -l scripts/check_service.sh
  echo "=== ps ==="
  ps -e | head
  echo "=== top ==="
  top -b -n 1 | head -n 15
  echo "=== tail ==="
  tail -n 5 logs/service-check.log
  echo "=== cat ==="
  cat logs/service-check.log
} > "$LOG" 2>&1
echo wrote "$LOG"
