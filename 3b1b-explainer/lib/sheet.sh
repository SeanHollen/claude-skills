#!/usr/bin/env bash
# Contact sheet: frames at 35%, 70% and the end of each video, 3 per row, to check layout.
# Usage: sheet.sh <media dir> <out.png> Scene1 Scene2 ...   (max ~4 scenes per sheet so it stays legible)
set -e
MED=$1; OUT=$2; shift 2
TMP=$(mktemp -d)
args=""; n=0
for s in "$@"; do
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$MED/$s.mp4")
  i=0
  for p in 0.35 0.7 0.97; do
    ffmpeg -loglevel error -y -ss "$(python3 -c "print($d*$p)")" -i "$MED/$s.mp4" -frames:v 1 -vf scale=640:-1 "$TMP/${s}_$i.png"
    args="$args -i $TMP/${s}_$i.png"; i=$((i+1)); n=$((n+1))
  done
done
layout=$(python3 -c "print('|'.join(f'{c*640}_{r*360}' for r in range($n//3) for c in range(3)))")
ffmpeg -loglevel error -y $args -filter_complex "xstack=inputs=$n:layout=$layout" "$OUT"
echo "$OUT"
