#!/data/data/com.termux/files/usr/bin/bash
set -eu
ROOT="$(cd "$(dirname "$0")" && pwd)"
python "$ROOT/scripts/build_catalogue.py"
cd "$ROOT/web"
PORT="${PORT:-8788}"
echo "PERFECT-OS Nova Lake Lab: http://127.0.0.1:$PORT"
exec python -m http.server "$PORT" --bind 0.0.0.0
