#!/data/data/com.termux/files/usr/bin/bash

BASE="$HOME/PERFECT-OS/INTEGRATIONS/INTEL-CORE-ULTRA/nova-lake-lab"
WEB="$BASE/web"
RUN="$BASE/run"
LOG="$BASE/logs/server.log"

mkdir -p "$RUN" "$BASE/logs"

while true; do
    if ! curl -fsS http://127.0.0.1:8788/ >/dev/null 2>&1; then
        cd "$WEB" || exit 1
        echo "[$(date)] Starting Nova Lake Lab" >> "$LOG"
        python -m http.server 8788 --bind 0.0.0.0 >> "$LOG" 2>&1 &
        SERVER_PID=$!
        echo "$SERVER_PID" > "$RUN/server.pid"

        wait "$SERVER_PID"
        rm -f "$RUN/server.pid"
        echo "[$(date)] Server stopped; restarting" >> "$LOG"
    fi

    sleep 5
done
