---
name: design-tuner
description: Build a phone-friendly tuner page (hosted wherever you like, plain static files) that shows a UI change the user asked for, or you built or plan to build, at the top, with sliders, toggles, dropdowns and color pickers underneath for every relevant design value (spacing, sizes, radius, colors, fonts, layout). For bigger redesigns it shows several design options as tabs above the preview. The user tunes it and taps "Copy for your agent" (or "Send to Claude" with the optional bundled service); you apply the exact values to the real code. Use when the user says "design tuner", "let me tune this", "give me sliders", "let me play with the spacing/sizes", "show me options", "I want to adjust the design myself", or after building a visual change they will want to fine-tune.
---

# Design tuner

Before starting, read `~/.claude/skill-notes/design-tuner.md` if it exists: it holds this machine's paths, URLs and services for this skill.

A tuner is just a web page plus data: `app/index.html` (the shared page that draws every slider, mark, toggle, section card, the preview/settings split handle and the bottom bar), a `tuner.json` (the controls) and `variants/<id>.html` (the preview for each option). **Host it however you like.** No server and nothing from this folder has to run on anyone's machine: the page is plain HTML/JS that runs in the viewer's browser.

**Standalone (default, any host):** make a folder with `index.html` (a copy of `app/index.html`, which you may read and adapt, or write your own page that follows the behaviour described here), `tuner.json` and `variants/`, and serve it from wherever your environment already serves pages: a static file host, GitHub Pages, Vercel/Netlify, an artifact/preview feature of your agent, your project's own dev server. The page loads `tuner.json` and `variants/*.html` by relative URL, so they must sit next to it. With no tuner server behind it, the bottom bar shows **Copy for your agent**: the user taps it and pastes the values (a readable list plus JSON) to you.

**Optional: the bundled tuner service** (`server.py`, stdlib Python) adds a **Send to Claude** button that posts the values straight into the agent thread, private/public access per tuner, and an index of tuners. Use it only if you want those. Run `python3 <skill dir>/server.py` as a long-running service with `DT_BASE_URL` (public URL prefix ending in `/tuner/`), `DT_TUNERS` (a folder outside the skill for the tuners), optionally `DT_PORT` (default 4440), `DT_STATE` (default `~/.local/share/design-tuner`) and `DT_SEND_CMD` (command that posts a message into an agent thread; thread id and message are appended). Private viewers are recognised by Tailscale's `Tailscale-User-Login` header; anyone else sees a tuner only when its public switch is on. Record the chosen values in the notes file. `bin/tuner-new` scaffolds a tuner for this service.

A control moved off its starting value turns orange (dot by the label, orange slider, "was X" by the value) and gets its own small Reset button that puts back just that setting; the bottom bar's Reset still resets the whole option. Nothing to do per tuner.

Page layout (a drag handle between the preview and the settings resizes the two areas, remembered per device; no title or description text at the top: the Public pill sits in the preview's row; each section is one card whose top row is the header (chevron, Open/Close), never a separate box; the page itself never scrolls, so the phone browser's bar doesn't slide in and out; only the settings scroll, in their own area): option tabs (only when there are 2+ variants) → fixed live preview → controls grouped in cards → "Anything else for Claude" note → bottom bar: Reset, Copy, **Send to Claude**, plus a "Public: on/off" pill at the top.

## Make one

1. Start from `template/demo` (copy it to a new folder named after the tuner, kebab-case). Standalone: also copy `app/index.html` into it as `index.html`. With the bundled service: `DT_TUNERS=<tuners dir> DT_BASE_URL=<public base URL>/tuner/ <skill dir>/bin/tuner-new <name>` does the copy and sets `thread` so Send messages this conversation.
2. Edit `tuner.json`:
   - `title`, `subtitle`, and `target`: which real files and selectors/props the values map to (the receiving turn uses it).
   - `variants`: `[{id, label, description?, groups}]`. **One variant** for tuning a single design (no tabs shown). **2-4 variants** for a redesign: genuinely different approaches (layout, structure, density), each with its own controls. Shared controls can go in top-level `groups`, used by any variant without its own.
   - Control types: `range` {min,max,step,value,unit}, `toggle` {value: bool}, `select` / `segment` {options:[{value,label}], value} (segment = buttons, for 2-5 choices), `color` {value:"#rrggbb"}, `text` {value}. All take `id`, `label`, optional `help`.
3. Write `variants/<id>.html` for each variant: a `<style>` block, markup, and a `<script>` for behaviour (the page re-runs it each time the option is shown; find elements through `document.getElementById("stage")`). Read values as `var(--t-<id>)`. Toggles/selects/segments also set `data-<id>="value"` on `#stage` (`#stage[data-layout="grid"] .x {...}`). `data-text="<id>"` elements get a text control's value. Delete the demo variant files you don't use.
4. Build the preview as close to the real screen as possible: actual markup, copy and current CSS values, the real theme (check whether the user's device is dark or light), at phone width (~400px), with realistic content and a few instances if spacing matters. **It must be interactive wherever the real screen is**: buttons, Show/Hide, expand/collapse, tabs, toggles and taps in the preview do what they do in the app, so the user can test the interaction while tuning. Never ship a preview that is a dead picture of an interactive screen. Start each control at the **current real value**, with a sensible range around it. Plain labels ("Space between rows", not "row-gap"); a label must make sense on its own, because it is shown as a marker name on other sliders ("Reply text size", not "Text size").
   - **Go overboard on settings.** Expose every measurement of the element and of its surroundings, not a summary: each padding side pair, each gap, each font size and line height, each radius, each avatar/icon size, each offset, every divider (on/off, space above, space below, inset, thickness), badge positions. 30-50 controls is normal. Never fold several real values into one slider ("space between posts" must be: space above, space below, line on/off, line position). Group them (4-9 per group); a group with `"collapsed": true` starts folded (use it for the least likely groups). Each group heading shows how many of its settings the user changed.
   - **Matching marks** (marks on a slider showing where it would equal the same kind of value elsewhere, so the user can line things up). Give every `range` a `"kind"` shared by values they may want equal: `"text"` (all font sizes), `"line"`, `"space"` (gaps and paddings), `"indent"`, `"radius"`, `"avatar"`. The page then draws a mark under each slider for the current value of every other slider of that kind; marks move live as those sliders move, the slider lands exactly on a mark when dragged near it, a tap on a mark sets it, and "Matches: ..." names what it equals. Marks sit on the slider (the tick crosses the track) with value and short name ("16 Post") in one small line under it, and a matching tick turns green; there is no "Matches:" line (compact sliders). Close marks stagger onto two rows so each tick is labelled. Labels are shortened by dropping "text size"/"size"/"line height", so name controls so the rest still says what it is. For values that are NOT controls in this tuner but exist on the same or neighbouring screens (the real post-page text size, the tab bar height), add fixed marks: `"marks": [{"value": 15, "label": "Post page reply text"}]`, read from the real code.
5. **Test it before sending the link** (a toggle that cannot be tapped is easy to miss): open the URL in a headless browser at 400px wide with touch, tap every kind of control once (a real tap at its centre, not a scripted value change) and each interactive part of the preview, and check the value and the preview change and there are no page errors. Look at one screenshot.
6. Put it online wherever you host pages and check the URL returns 200 and loads `tuner.json` (with the bundled service no restart is needed: it reads files on each request).
7. Reply with a short line on what's tunable (and what each option is, if tabs), then the URL on its own line near the bottom. Standalone: tell the user to tap "Copy for your agent" and paste the result back to you when they're done.

## When the values arrive

Standalone: the user pastes the copied list and JSON into the chat; treat it as below. With the bundled service:


Send posts `{variant, values, changed, note}` to the server, which saves `tuners/<name>/saved.json` (+ `history.jsonl`) and sends a message to the agent thread (the notes file gives the command). That starts a turn here beginning `[Automatic message from the design tuner]` with the chosen option, every value (changed ones marked) and the user's note. It is the user's own tap (Save is restricted to private viewers), so act on it:

1. Apply the values to the real code exactly (no rounding, no re-interpreting), using `target` to map ids. If they picked one option out of several, build that one. Treat the note as a design request.
2. Ship as the project normally does (agent-ship etc.).
3. Reply briefly: which option, old → new for changed values only.
4. If they want another round, update the same tuner (same URL): set starting values to what they chose, add/remove controls or options they asked about. Drafts are kept per device; change a control's `id` if its meaning changes.

If the turn never arrives but the user says "ok", read `tuners/<name>/saved.json`.

## If the link shows "This page is private" for the user (bundled service only)

The private screen says what to do and re-checks itself every few seconds; a browser once seen as private keeps a cookie and stays recognised; every request is logged (the notes file gives the log path) as private / cookie / public. Never tell the user a guess: read the log for their request first and say what it shows. Don't flip the public switch for them unasked (public visitors can't Send).

## Access (bundled service only)

- Private viewers (as identified by the hosting layer; the notes file says how) get everything: Save, the public pill, the index.
- Everyone else: 404 unless that tuner's public flag (`<tuner data dir>/public/<name>`) is on; then view + Copy only, never Save. Default off.
