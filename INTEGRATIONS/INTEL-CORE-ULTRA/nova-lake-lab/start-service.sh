#!/data/data/com.termux/files/usr/bin/bash

BASE="$HOME/PERFECT-OS/INTEGRATIONS/INTEL-CORE-ULTRA/nova-lake-lab"
RUN="$BASE/run"
mkdir -p "$RUN" "$BASE/logs"

if [ -f "$RUN/supervisor.pid" ] &&
   kill -0 "$(cat "$RUN/supervisor.pid")" 2>/dev/null; then
    echo "Nova Lake supervisor already running."
else
    nohup bash "$BASE/service.sh" \
      >> "$BASE/logs/supervisor.log" 2>&1 </dev/null &
    echo $! > "$RUN/supervisor.pid"
    echo "Nova Lake supervisor started."
fi
