#!/usr/bin/env bash
# connect-device/serve.sh <mac|linux> [port]: fill in the setup script and serve it on this box's LAN address, then print the
# ONE line for the user (as a copy block in the chat). Progress lands in $CONNECT_DEVICE_DIR/server.log as GET /r--<step>.
# CONNECT_DEVICE_DIR defaults to $XDG_DATA_HOME/connect-device (or $HOME/.local/share/connect-device).
# Key: ~/.ssh/device-admin (made on first use; never give this key to sandboxed agent runs).
set -euo pipefail
kind=${1:?mac or linux}; port=${2:-8899}
here=$(cd "$(dirname "$0")" && pwd)
D=${CONNECT_DEVICE_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/connect-device}; mkdir -p "$D/www"
[ -f ~/.ssh/device-admin ] || ssh-keygen -q -t ed25519 -N '' -C device-admin -f ~/.ssh/device-admin
ip=$(ip -4 route get 1.1.1.1 2>/dev/null | grep -oP 'src \K[\d.]+')
key=$(cat ~/.ssh/device-admin.pub)
sed -e "s#__BOX__#$ip:$port#" -e "s#__KEY__#$key#" "$here/$kind-setup.sh" > "$D/www/$kind"
if ! curl -s -m 2 -o /dev/null "http://127.0.0.1:$port/$kind"; then
  # fully detached (setsid, every fd redirected), so a caller capturing this script's output doesn't wait on the server
  (cd "$D/www" && setsid nohup python3 -m http.server "$port" --bind 0.0.0.0 </dev/null >> "$D/server.log" 2>&1 &)
  sleep 1
fi
curl -s -m 2 -o /dev/null -w '' "http://127.0.0.1:$port/$kind" || { echo "server did not start" >&2; exit 1; }
echo "curl $ip:$port/$kind | bash"
