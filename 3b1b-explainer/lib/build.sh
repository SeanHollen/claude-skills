#!/usr/bin/env bash
# Render scenes at 720p30 in parallel, copy MP4 + last-frame poster JPG to ../media/.
# Usage: ./build.sh scenes.py "SceneA SceneB ..."   (second arg optional: defaults to every Scene class)
set -e
cd "$(dirname "$0")"
FILE=${1:-scenes.py}
SCENES=${2:-$(grep -oP '^class \K\w+(?=\((Base|Scene)\))' "$FILE" | grep -v '^Base$' | tr '\n' ' ')}
mkdir -p ../media logs
for s in $SCENES; do rm -f "media/videos/$(basename "${FILE:-algos.py}" .py)/720p30/$s.mp4"; done
for s in $SCENES; do manim -qm --disable_caching "$FILE" "$s" > "logs/$s.log" 2>&1 & done
wait
stem=$(basename "$FILE" .py)
for s in $SCENES; do
  f=media/videos/$stem/720p30/$s.mp4
  if [ -f "$f" ]; then
    cp "$f" "../media/$s.mp4"
    ffmpeg -y -loglevel error -sseof -0.1 -i "$f" -frames:v 1 -q:v 4 "../media/$s.jpg"
    printf "ok %s %.0fs\n" "$s" "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")"
  else echo "FAIL $s (see logs/$s.log)"; fi
done
