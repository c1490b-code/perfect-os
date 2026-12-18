#!/data/data/com.termux/files/usr/bin/bash

BASE="$HOME/PERFECT-OS/INTEGRATIONS/INTEL-CORE-ULTRA/nova-lake-lab"
RUN="$BASE/run"

if [ -f "$RUN/supervisor.pid" ]; then
    kill "$(cat "$RUN/supervisor.pid")" 2>/dev/null || true
    rm -f "$RUN/supervisor.pid"
fi

if [ -f "$RUN/server.pid" ]; then
    kill "$(cat "$RUN/server.pid")" 2>/dev/null || true
    rm -f "$RUN/server.pid"
fi

echo "Nova Lake service stopped."
