---
name: 3b1b-explainer
description: Build a 3Blue1Brown-style visual explainer of a math, CS or science idea (a paper, a tweet about a result, an algorithm, a proof) as a phone-friendly Claude Artifact with manim animations. Use when Sean says "3b1b explanation", "explain this like 3Blue1Brown", "make an explainer", "visualize how this works", "animate this", or shares a paper or tweet and asks what it means.
---

# 3b1b-style explainers

The finished product is a Claude Artifact that Sean opens on his iPhone. It has short sections, and each section has one idea, one **step-through animation** and as little text as possible. The animation is a stepper, not a video (Sean, 2026-11-26). It has two modes. **Next / Back** (and the progress dots) jump straight to a step's finished picture with nothing playing, so Sean can read everything while it stays paused. **Play** animates from the current step and keeps going through the steps until he taps Pause.

## 1. Understand the subject first

- Get the actual source. For tweets, use `https://api.fxtwitter.com/<user>/status/<id>` (it returns JSON with the text, media and quoted tweet). For papers, alphaXiv pages have a `.md` version (`https://www.alphaxiv.org/abs/<id>.md`), and arXiv has the abstract and PDF.
- Find the one sentence the viewer should leave with. Then find the 4 to 10 steps that build up to it, from what a smart non-expert already knows.
- Be accurate. If you simplify, say so in one short line on the page. Never invent details of a result. If you don't know how something works, show less.

- **Ground every animation in the real objects** (Sean, 2026-11-26, about Pan): start from the thing the viewer knows, such as the actual matrices A, B and C, and show how each abstract symbol maps onto it before working with the abstraction. A grid of colored squares labeled "terms" means nothing until you've shown which matrix entries they are and where each one ends up.
- **Make each entry's pseudocode self-contained.** Don't call a helper that is only defined in another section. Restate it, or write the algorithm out in full with comments, and say plainly when a detail is simplified.
- **Check the construction in a real source before animating it.** If you can't explain where every term goes, look it up rather than hand-waving. Papers on arXiv and the ACM digital library usually spell it out.

## 2. Plan the story, one animation per step

For each step, write down:
- **The picture.** Something that moves and shows the mechanism, not a slide of text. For example: a row and a column lighting up into a cell, a tree branching 7 ways, a laser zeroing out a grid, a gap in a strip of coefficients getting filled.
- **The caption.** One short line, under about 12 words.
- **The payoff formula** that appears at the end, if there is one.

Patterns that work:
- **Count it.** A counter ticks up while the work happens (n³ multiplications).
- **Before and after.** Show the naive version, then the clever one replacing it (8 products → 7).
- **Recursion.** A tree or grid gets finer, with the formula for the total at the end.
- **A slider.** `ValueTracker` plus `always_redraw` to make a quantity shrink or grow (ε → 0).
- **A chart.** `Axes` or `NumberLine` with a moving dot for progress or record values.
- **Elimination.** Fade most things to grey and keep the survivors in yellow.

## 3. Steps and pacing (Sean's feedback, 2026-11-26)

- **Aim for about 20 steps per animation** (Sean, 2026-11-26: "I expect like 20 keyframes, not 4"). `Base` makes every `self.play()` its own step automatically. A `title()` or `caption()` joins the play right after it. `self.wait()` is never a step. A pure `FadeOut` never ends a step, because it joins the next one. Use `with self.group():` to merge a burst of quick plays into one step, and `self.step()` to force a break. For a long, carefully staged scene, set `auto = False` and place `self.step()` by hand (see `Strassen`).
- **End every step at its peak** (Sean, 2026-11-26): the step's last frame is what he sees when paused, so it must show the step's point at full strength, with highlights lit and the new formula written. Never end a step with a reset, an un-highlight, a fade-back or an `Indicate`/`Flash` (they return to normal). Do the un-highlighting at the start of the next step, in the same play that lights the next thing. Use persistent color changes (`set_fill`/`set_stroke`) for anything that must stay visible.
- **Split simultaneous animations into separate plays** to get more steps: one row at a time, one term at a time, one arc at a time.
- **Every step must end on a frame with content** (Sean: "each keyframe should have content"). After `build.sh`, run the blank-frame check below and fix any step whose end frame is empty, usually by moving a clear-out into the next step.
- Inside a step there's a short reading pause after new text, handled automatically by `Base`.
- Only one caption on screen at a time, at the bottom. The title stays at the top.
- The last frame of the last step becomes the poster, so the section looks complete before anyone taps Start.
- Keep each video to 20 to 60 s, except for a central algorithm or proof. **Show every equation step there** (Sean, 2026-11-26, about Strassen): build each formula on the picture one at a time, then expand and verify it (for example, cross out the terms that cancel). 2 to 3 min is fine. A summary slide of the final formulas is not enough. `Strassen` in `example_scenes.py` is the model.
- Text must be readable at phone width. Caption size 28 and formulas 34 or larger, at 720p.

## 4. Tools

Manim Community is installed without root (details in `~/code/manim/CLAUDE.md`). The `manim` command is on PATH and includes LaTeX (TinyTeX) for `MathTex`.

Files in this skill's `lib/`:
- `style.py`: color tokens, `T()` for text, `M()` for math, and the `Base` scene class (title, caption with automatic reading pauses, auto-wait after `Write`), plus `grid()`. Copy it next to your scene file and `from style import *`.
- `build.sh`: renders every scene in parallel at 720p30 with `--save_sections`, then writes `../media/steps/<Scene>/NN.mp4`, `NN.jpg` (the step's last frame), `last.jpg` and `../media/steps.json`. Run it as `FILE=scenes.py ./build.sh`, or add `SCENES="A B"` for a subset.
- `stepper.html`: the player's CSS, the markup block per scene and the JS (it fetches `media/steps.json`). Copy it into the page. It layers the clip over a still image: the step's starting frame while the clip loads, and its end frame once the clip ends or fails. It preloads every step picture once the animation is near the screen, so Next and Back respond instantly on a phone connection, and it dims the picture if one isn't ready yet. So a step never shows a blank screen, even when iPhone Safari is slow to start the clip. `build.sh` re-encodes each clip (H.264 Main, yuv420p, faststart) for the same reason.
- `example_scenes.py`: 11 working scenes from the matmul explainer (grids, recursion tree, ε slider with interpolation, laser sweep, 3-AP-free hashing, polynomial packing strips). Copy patterns from it.

Manim gotchas already hit:
- `VGroup.set_color_by_tex` doesn't exist. Color glyphs by index instead, e.g. `tex[0][:2].set_color(YEL)`.
- With `NumberLine(include_numbers=True)`, pass `font_size=` to `NumberLine` itself, not inside `decimal_number_config`.
- Parallel renders can race on LaTeX. If one fails with "latex failed but did not produce a log file", re-render just that scene.
- `-ql` is good for fast drafts. Use `-qm` (720p30) for publishing, which keeps each video around 0.5 to 1.2 MB.

## 5. Check before publishing

Tile each scene's `NN.jpg` step-end frames with ffmpeg (`-pattern_type glob -i 'Scene/[0-9]*.jpg' -vf "scale=320:-1,tile=6x4"`) and look at them. Then flag nearly empty end frames with PIL from the manim env: crop away the title and caption bands, and flag the frame if its max brightness is below 120. Check for overlapping text, things running off the frame, a formula sitting on top of the caption, and empty frames. Fix and re-render only the broken scenes. One round of fixes is enough; don't loop.

## 6. Build and publish the page

- Folder: `~/code/artifacts/<short-name>/` with `index.html`, `media/` (MP4 and JPG), `scenes/` (the scene file, `style.py`, `build.sh`) and `ARTIFACT.md`. This follows the global artifact rules.
- Page style: dark blackboard look (the same tokens as `style.py`), a single column, Newsreader serif plus IBM Plex Mono.
- Embed each animation with the stepper block from `lib/stepper.html` (`data-scene="X"`).
- Keep the text short: a heading and one or two sentences per section. Put details (pseudocode, caveats) after the video, never before it.
- Publishing: supporting files must be under the scratchpad or the working directory. Copy `media/steps` and `media/steps.json` into `<scratchpad>/pub/media/`, then publish `index.html` with `root` set to that pub folder and a `files` map of every file (make it with an os.walk script). A publish takes at most 255 files, so split bigger sets across 2 publishes to the same path.. Because of the file count, the gallery won't make a thumbnail automatically. To update, publish again from the same `index.html` path.
- Commit in `~/code/artifacts` and give Sean the link on the last line.

Reference builds: `~/code/artifacts/matmul-nine-fourths/` (canvas-only explainer) and `~/code/artifacts/matmul-algorithms/` (manim steppers plus pseudocode).
