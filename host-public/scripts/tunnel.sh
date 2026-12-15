#!/usr/bin/env bash
# Usage: tunnel.sh start <port> <logdir> | stop <port> | list
# Opens a Cloudflare quick tunnel to 127.0.0.1:<port>, detached, and prints the public URL once it serves.
set -euo pipefail
CF="$HOME/.local/bin/cloudflared"
STATE="$HOME/.local/state/host-public"   # <port>.url = current public URL per port

ensure_cf() {
  command -v cloudflared >/dev/null 2>&1 && CF=$(command -v cloudflared) && return
  [ -x "$CF" ] && return
  mkdir -p "$(dirname "$CF")"
  case "$(uname -m)" in x86_64) A=amd64;; aarch64|arm64) A=arm64;; armv7l) A=arm;; *) echo "unsupported arch" >&2; exit 1;; esac
  curl -sSL -o "$CF" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$A"
  chmod +x "$CF"
}

case "${1:-}" in
  start)
    PORT=${2:?port}; LOG=${3:?logdir}; mkdir -p "$LOG" "$STATE"; ensure_cf
    if pgrep -f "cloudflared tunnel .*127.0.0.1:$PORT\$" >/dev/null && [ -s "$STATE/$PORT.url" ]; then
      echo "$(cat "$STATE/$PORT.url") (already running)"; exit 0
    fi
    curl -s -o /dev/null -m 5 "http://127.0.0.1:$PORT" || { echo "nothing answering on 127.0.0.1:$PORT — start the server first" >&2; exit 1; }
    setsid nohup "$CF" tunnel --no-autoupdate --url "http://127.0.0.1:$PORT" > "$LOG/tunnel-$PORT.log" 2>&1 < /dev/null &
    URL=""
    for _ in $(seq 1 40); do URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG/tunnel-$PORT.log" | head -1 || true); [ -n "$URL" ] && break; sleep 1; done
    [ -z "$URL" ] && { echo "no URL; see $LOG/tunnel-$PORT.log" >&2; exit 1; }
    for _ in $(seq 1 20); do
      CODE=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$URL" || true)
      [ "$CODE" = 200 ] && { echo "$URL" > "$STATE/$PORT.url"; echo "$URL"; exit 0; }
      sleep 2
    done
    echo "$URL (WARNING: last public check returned $CODE — e.g. 403 = dev server host check, 502 = server down)" ; exit 2 ;;
  stop) pkill -f "cloudflared tunnel .*127.0.0.1:${2:?port}\$" && echo stopped || echo "no tunnel for port $2"; rm -f "$STATE/$2.url" ;;
  list) pgrep -ax cloudflared || echo "no tunnels"; for f in "$STATE"/*.url; do [ -e "$f" ] && echo "port $(basename "$f" .url): $(cat "$f")"; done; true ;;
  *) echo "usage: $0 start <port> <logdir> | stop <port> | list" >&2; exit 1 ;;
esac
