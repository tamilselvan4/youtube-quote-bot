#!/bin/bash

# Load PATH with Homebrew and Python
export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/3.13/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

MODE="${1:-auto}"
LOG_FILE="$DIR/output/cron_${MODE}.log"
mkdir -p "$DIR/output"

echo "=== Running YouTube Quote Bot: $(date) [Mode: $MODE] ===" >> "$LOG_FILE"

# Wait for Wi-Fi / DNS after Mac wake from sleep (up to 180s)
WAIT_SECS=0
MAX_WAIT=180
while ! /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -c "import socket; socket.create_connection(('generativelanguage.googleapis.com', 443), timeout=3).close()" 2>/dev/null; do
    if [ "$WAIT_SECS" -ge "$MAX_WAIT" ]; then
        echo "[network] Timed out after ${MAX_WAIT}s waiting for DNS/connectivity; proceeding anyway." >> "$LOG_FILE"
        break
    fi
    if [ "$WAIT_SECS" -eq 0 ]; then
        echo "[network] Waiting for DNS/network connectivity after wake..." >> "$LOG_FILE"
    fi
    sleep 5
    WAIT_SECS=$((WAIT_SECS + 5))
done
if [ "$WAIT_SECS" -gt 0 ] && [ "$WAIT_SECS" -lt "$MAX_WAIT" ]; then
    echo "[network] Network ready after ${WAIT_SECS}s." >> "$LOG_FILE"
fi

# Run with caffeinate (-i prevents idle sleep during check/render/upload) and unbuffered output (-u).
# Checks Oracle VM first, attempts recovery if needed, and falls back to Mac only if VM still fails.
# Pending offline alerts are flushed independently by com.tamilselvans.youtube-quote-bot.alerts.
caffeinate -i /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -u check_vm_and_fallback.py --mode "$MODE" >> "$LOG_FILE" 2>&1
EXIT_CODE=$?
echo "=== Finished YouTube Quote Bot [Exit: $EXIT_CODE] ===" >> "$LOG_FILE"
exit $EXIT_CODE
