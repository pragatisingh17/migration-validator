#!/usr/bin/env bash
# Check whether a named process is running and append the result to a log file.
# Usage: ./scripts/check_service.sh [process_name] [log_file]

set -u

SERVICE="${1:-postgres}"
LOG_FILE="${2:-logs/service-check.log}"
mkdir -p "$(dirname "$LOG_FILE")"

timestamp() {
  date -u +"%Y-%m-%dT%H:%M:%SZ"
}

running=1
if command -v pgrep >/dev/null 2>&1; then
  if pgrep -x "$SERVICE" >/dev/null 2>&1; then
    running=0
  fi
elif command -v tasklist >/dev/null 2>&1; then
  if tasklist /FI "IMAGENAME eq ${SERVICE}.exe" | grep -i "$SERVICE" >/dev/null 2>&1; then
    running=0
  fi
else
  printf '%s ERROR unable to inspect processes on this machine\n' "$(timestamp)" | tee -a "$LOG_FILE"
  exit 2
fi

if [[ "$running" -eq 0 ]]; then
  printf '%s OK %s is running\n' "$(timestamp)" "$SERVICE" | tee -a "$LOG_FILE"
  exit 0
fi

printf '%s ERROR %s is not running\n' "$(timestamp)" "$SERVICE" | tee -a "$LOG_FILE"
exit 1
