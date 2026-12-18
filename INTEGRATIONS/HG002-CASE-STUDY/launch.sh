#!/data/data/com.termux/files/usr/bin/bash
set -eu

HERE="$(cd "$(dirname "$0")" && pwd)"
SOURCE="$HERE/source"
PORT=8771
PIDFILE="$HERE/logs/viewer.pid"
LOG="$HERE/logs/viewer.log"

mkdir -p "$HERE/logs"

case "${1:-viewer}" in
  viewer)
    if curl -fsS "http://127.0.0.1:$PORT/" >/dev/null 2>&1; then
      echo "HG002 viewer already running: http://127.0.0.1:$PORT/"
    else
      if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
        echo "Viewer process exists but is not responding."
        exit 1
      fi

      nohup python -m http.server "$PORT" \
        --bind 127.0.0.1 \
        --directory "$SOURCE" \
        > "$LOG" 2>&1 &

      echo $! > "$PIDFILE"
      sleep 2

      if ! curl -fsS "http://127.0.0.1:$PORT/" >/dev/null; then
        echo "Viewer failed to start. Check $LOG"
        exit 1
      fi

      echo "HG002 viewer started."
    fi

    URL="http://127.0.0.1:$PORT/"
    echo "$URL"
    if command -v termux-open-url >/dev/null 2>&1; then
      termux-open-url "$URL"
    fi
    ;;

  status)
    echo "PERFECT-OS HG002 module"
    echo "Source: $SOURCE"
    echo "Python: $(python --version 2>&1)"
    for tool in samtools bcftools tabix; do
      if command -v "$tool" >/dev/null 2>&1; then
        echo "$tool: $(command -v "$tool")"
      else
        echo "$tool: not installed"
      fi
    done
    echo "Viewer: $(curl -s -o /dev/null -w '%{http_code}' \
      "http://127.0.0.1:$PORT/" || true)"
    ;;

  compare)
    shift
    exec python "$SOURCE/analysis/compare_variants.py" "$@"
    ;;

  stop)
    if [ -f "$PIDFILE" ]; then
      PID="$(cat "$PIDFILE")"
      kill "$PID" 2>/dev/null || true
      rm -f "$PIDFILE"
    fi
    echo "HG002 viewer stop requested."
    ;;

  *)
    echo "Usage: $0 {viewer|status|compare|stop}"
    exit 2
    ;;
esac
