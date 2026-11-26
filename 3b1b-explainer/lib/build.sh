#!/usr/bin/env bash
# Render scenes at 720p30 in parallel with one video per step (manim sections),
# then write ../media/steps/<Scene>/NN.mp4 + NN.jpg (last frame) and ../media/steps.json.
# Usage: ./build.sh              (all scenes)   SCENES="Pan Bini" ./build.sh   (subset)
set -e
cd "$(dirname "$0")"
FILE=${FILE:-scenes.py}
SCENES="${SCENES:-$(grep -oP '^class \K\w+(?=\(Base\))' $FILE | tr '\n' ' ')}"
OUT=media/videos/${FILE%.py}/720p30/sections
mkdir -p logs ../media/steps
for s in $SCENES; do rm -f "$OUT/$s"_*.mp4 "$OUT/$s.json"; done
for s in $SCENES; do manim -qm --save_sections --disable_caching $FILE $s > logs/$s.log 2>&1 & done
wait
OUTDIR=$OUT python3 - $SCENES <<'PY'
import json, os, shutil, subprocess, sys
out = os.environ["OUTDIR"]
man_path = "../media/steps.json"
man = json.load(open(man_path)) if os.path.exists(man_path) else {}
for s in sys.argv[1:]:
    j = os.path.join(out, f"{s}.json")
    if not os.path.exists(j):
        print("FAIL", s); continue
    secs = [x for x in json.load(open(j)) if float(x["duration"]) > 0.05]
    d = f"../media/steps/{s}"
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    steps = []
    for i, x in enumerate(secs):
        src = os.path.join(out, x["video"])
        # re-encode: clean H.264 + faststart so iPhone Safari plays each clip reliably
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-c:v", "libx264", "-profile:v", "main", "-pix_fmt", "yuv420p",
                        "-crf", "26", "-preset", "veryfast", "-movflags", "+faststart", "-an", f"{d}/{i:02d}.mp4"], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-0.1", "-i", src, "-frames:v", "1", "-q:v", "5", f"{d}/{i:02d}.jpg"], check=True)
        steps.append({"t": "" if x["name"] == "autocreated" else x["name"], "d": round(float(x["duration"]), 2)})
    shutil.copy(f"{d}/{len(steps) - 1:02d}.jpg", f"{d}/last.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/00.mp4", "-frames:v", "1", "-q:v", "5", f"{d}/first.jpg"], check=True)
    man[s] = steps
    print(f"ok {s}: {len(steps)} steps, {sum(t['d'] for t in steps):.0f}s")
json.dump(man, open(man_path, "w"), ensure_ascii=False, indent=1)
PY
