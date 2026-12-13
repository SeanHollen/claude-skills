---
name: design-tuner
description: Build a phone-friendly tuner page (hosted on this machine via Tailscale) that shows a UI change Sean asked for, or Claude built or plans to build, at the top, with sliders, toggles, dropdowns and color pickers underneath for every relevant design value (spacing, sizes, radius, colors, fonts, layout). For bigger redesigns it shows several design options as tabs above the preview. Sean tunes it and taps "Send to Claude"; the exact values arrive in the T3 thread as a new message and Claude applies them to the real code. Use when Sean says "design tuner", "let me tune this", "give me sliders", "let me play with the spacing/sizes", "show me options", "I want to adjust the design myself", or after building a visual change he will want to fine-tune.
---

# Design tuner

Runs as `design-tuner.service` (`~/code/design-tuner/server.py`, 127.0.0.1:4440), Funnel path `/tuner` on :10000.
Each tuner: `https://seanhollen-gti.tail017c30.ts.net:10000/tuner/<name>/`. Index of all tuners: `.../tuner/`.
Read `~/code/design-tuner/CLAUDE.md` only if something in the service itself needs changing.

A control he has moved off its starting value turns orange (dot by the label, orange slider, "was X" by the value), so he can see what he picked; nothing to do per tuner.

Page layout: option tabs (only when there are 2+ variants) → sticky live preview → controls grouped in cards → "Anything else for Claude" note → bottom bar: Reset, Copy, **Send to Claude**, plus a "Public: on/off" pill at the top.

## Make one

1. `~/code/design-tuner/bin/tuner-new <name>` (kebab-case). It copies `tuners/demo` and sets `thread` to this T3 thread (`$T3CODE_THREAD_ID`), so Send messages **this** conversation. Prints the folder and URL.
2. Edit `tuners/<name>/tuner.json`:
   - `title`, `subtitle`, and `target`: which real files and selectors/props the values map to (the receiving turn uses it).
   - `variants`: `[{id, label, description?, groups}]`. **One variant** for tuning a single design (no tabs shown). **2-4 variants** for a redesign: genuinely different approaches (layout, structure, density), each with its own controls. Shared controls can go in top-level `groups`, used by any variant without its own.
   - Control types: `range` {min,max,step,value,unit}, `toggle` {value: bool}, `select` / `segment` {options:[{value,label}], value} (segment = buttons, for 2-5 choices), `color` {value:"#rrggbb"}, `text` {value}. All take `id`, `label`, optional `help`.
3. Write `tuners/<name>/variants/<id>.html` for each variant: a `<style>` block, markup, and a `<script>` for behaviour (the page re-runs it each time the option is shown; find elements through `document.getElementById("stage")`). Read values as `var(--t-<id>)`. Toggles/selects/segments also set `data-<id>="value"` on `#stage` (`#stage[data-layout="grid"] .x {...}`). `data-text="<id>"` elements get a text control's value. Delete the demo variant files you don't use.
4. Build the preview as close to the real screen as possible (Sean, 2026-12-12): actual markup, copy and current CSS values, the real theme (his phone is dark), at phone width (~400px), with realistic content and a few instances if spacing matters. **It must be interactive wherever the real screen is**: buttons, Show/Hide, expand/collapse, tabs, toggles and taps in the preview do what they do in the app, so he can test the interaction while tuning. Never ship a preview that is a dead picture of an interactive screen. Start each control at the **current real value**, with a sensible range around it. Usually 6-14 controls per variant, plain labels ("Space between rows", not "row-gap").
5. **Test it before sending the link** (Sean, 2026-12-12, after a toggle that could not be tapped): open the URL in a headless browser at 400px wide with touch, tap every kind of control once (a real tap at its centre, not a scripted value change) and each interactive part of the preview, and check the value and the preview change and there are no page errors. Look at one screenshot.
6. No restart needed: the server reads files on each request. Check `curl -s -o /dev/null -w '%{http_code}' https://seanhollen-gti.tail017c30.ts.net:10000/tuner/<name>/` is 200.
7. Reply with a short line on what's tunable (and what each option is, if tabs), then the URL on its own line near the bottom. Mention the URL is on Tailscale port 10000 so the same link can be made public with the pill.

## When the values arrive

Send posts `{variant, values, changed, note}` to the server, which saves `tuners/<name>/saved.json` (+ `history.jsonl`) and runs `t3 thread send <thread> ...`. That starts a turn here beginning `[Automatic message from the design tuner]` with the chosen option, every value (changed ones marked) and Sean's note. It's Sean's own tap (Save is tailnet-only), so act on it:

1. Apply the values to the real code exactly (no rounding, no re-interpreting), using `target` to map ids. If he picked one option out of several, build that one. Treat the note as a design request.
2. Ship as the project normally does (agent-ship etc.).
3. Reply briefly: which option, old → new for changed values only.
4. If he wants another round, update the same tuner (same URL): set starting values to what he chose, add/remove controls or options he asked about. Drafts are kept per device; change a control's `id` if its meaning changes.

If the turn never arrives but Sean says "ok", read `tuners/<name>/saved.json`.

## If the link shows "This page is private" for Sean

On 2026-12-12 his first open showed only a dead-end "isn't shared" screen; minutes later the same link worked, with nothing changed on the server. The cause was never proven (most likely the phone's Tailscale was not carrying that first request, so it arrived from the public side). What is in place so it doesn't recur: the private screen now says what to do and re-checks itself every 4 s; a browser once seen on the tailnet keeps a cookie and stays recognised; every request is logged in `~/.local/share/design-tuner/access.log` as tailnet / cookie / public. So: never tell him a guess. Read the log for his request first, and say what it shows. Don't flip the public switch for him unasked (public visitors can't Send).

## Access

- Tailnet devices (header `Tailscale-User-Login`; Funnel strips spoofed ones) get everything: Save, the public pill, the index.
- Everyone else: 404 unless that tuner's public flag (`~/.local/share/design-tuner/public/<name>`) is on; then view + Copy only, never Save. Default off.
