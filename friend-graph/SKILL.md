---
name: friend-graph
description: Build a GitHub-style contribution graph of in-person meetups with a specific friend, extracted from iMessage history. Use when the user asks to visualize how often they hang out with someone, make a meetup calendar, or similar.
---

# Friend Graph

Extract in-person meetups with a specific friend from iMessage history and render them as a GitHub-style contribution calendar where each lit cell shows who was there and what happened.

**This skill encodes the exact tools, prompts, pitfalls, and file layout used on a real production run.** Do not generalize it — reproduce it.

## Prerequisites

- macOS (this workflow relies on iMessage + `imessage-exporter`)
- Full Disk Access granted to the terminal application (System Settings → Privacy & Security → Full Disk Access → add Terminal/iTerm/Claude Code)
- The friend's **phone number** (display name will not work as a filter)

## Inputs the user must provide

1. The friend's name (used only for directory naming and labels).
2. Their phone number in E.164 format (e.g. `+1XXXXXXXXXX`). If the user gives it as `+1 (XXX) XXX-XXXX`, strip formatting.
3. Optional: the friend's spouse/partner's first name (used for the `partner` tier label and color). Can be skipped.
4. Optional: a recurring third friend's first name (used for the `third` tier label and color). Can be skipped.
5. Output directory — defaults to `<work dir>/<friend>-chat/` (the current project folder) unless the user specifies otherwise.

Do NOT try to guess a phone number from the display name — `imessage-exporter`'s `-t` flag matches handles, not display names, and "does not match any participants" is the failure mode.

## Workflow

### Step 0 — Collect inputs with AskUserQuestion

Before running any shell commands, gather everything the skill needs in **one batched call** to the `AskUserQuestion` tool. Don't serialize into multiple turns. The user will always see an implicit "Other" option on every question — that's how they type free-text values like a name or phone number. Your explicit options exist mainly as format hints and sensible defaults.

Use exactly this question set:

```jsonc
AskUserQuestion({
  questions: [
    {
      question: "What is the friend's first name? (Used for directory naming, graph title, and labels. Click Other to type it.)",
      header: "Friend name",
      multiSelect: false,
      options: [
        { label: "Real first name", description: "Recommended — use their actual first name or how they're stored in Contacts" },
        { label: "Nickname or alias", description: "Use a private nickname if you don't want the real name in the output" }
      ]
    },
    {
      question: "What is their phone number in E.164 format? (e.g. +15551234567. Click Other to type it. This MUST be the phone handle — iMessage display names will not work as a filter.)",
      header: "Phone",
      multiSelect: false,
      options: [
        { label: "US number (+1…)", description: "Click Other and type the full number with country code, no spaces or dashes" },
        { label: "International number", description: "Click Other and type the full E.164-formatted number" }
      ]
    },
    {
      question: "Does this friend have a spouse or partner who shows up in some of your meetups? If yes, those meetups get their own color and tier. (Click Other to type the partner's first name.)",
      header: "Partner",
      multiSelect: false,
      options: [
        { label: "No partner to track", description: "Skip the partner tier entirely — all meetups stay in duo/third/group" },
        { label: "Yes — name in Other", description: "Recommended if the friend has a live-in partner. Type their first name via Other." }
      ]
    },
    {
      question: "Is there a recurring third friend who often joins you two? (The kind of person who turns a 1:1 friendship into a small group. Click Other to type their first name.)",
      header: "Third friend",
      multiSelect: false,
      options: [
        { label: "No recurring third", description: "Skip the third tier — mixed-group meetups still land in the 'group' tier" },
        { label: "Yes — name in Other", description: "Use this if there's one person who keeps showing up across multiple meetups" }
      ]
    }
  ]
})
```

After the call, parse the answers:
- **Friend name** — whatever the user typed in Other. If they selected an option without Other, fall back to asking again.
- **Phone** — strip spaces, dashes, parens, and leading `+` sanity-check. If the result doesn't look like E.164 (`+` followed by 10–15 digits), ask once more rather than proceeding.
- **Partner name** — null if "No partner to track" was selected, otherwise the Other text.
- **Third name** — null if "No recurring third" was selected, otherwise the Other text.

Store these as `FRIEND`, `PHONE`, `PARTNER`, `THIRD` variables you'll reference throughout the rest of the workflow. If `PARTNER` is null, you still have a `partner` tier in the template — just leave its CSS label as "+ Partner" and don't assign any meetups to it. Same for `THIRD`.

Do NOT proceed to Step 1 until `FRIEND` and `PHONE` are both populated.

### Step 1 — Install imessage-exporter

```bash
brew install imessage-exporter
```

Do NOT try to build from a source clone. On cargo 1.76 the source build fails with an `edition2024` requirement. Brew ships a working binary.

### Step 2 — Export the messages

Using the `FRIEND` and `PHONE` values from Step 0:

```bash
mkdir -p "${WORK_DIR:-.}"/$FRIEND-chat/$FRIEND-export
imessage-exporter -f txt -o "${WORK_DIR:-.}"/$FRIEND-chat/$FRIEND-export -t "$PHONE"
```

Notes:
- `-f txt` produces line-based text files (easier to read sequentially than HTML).
- `-t "$PHONE"` filters to conversations involving that handle. This includes the 1:1 DM **and every group chat** the friend is in.
- If the command prints `unable to open database file: .../Library/Messages/chat.db`, Full Disk Access is missing. Stop and tell the user to grant it, then relaunch the terminal.
- If it prints "does not match any participants", the phone number is wrong or not normalized. Do not invent one.

### Step 3 — Identify the date range

```bash
ls -la <work dir>/<friend>-chat/<friend>-export/
```

The main 1:1 file is named `<phone>.txt`. Read its first 5 lines and last 5 lines to get the export window.

Use the **Read** tool with `offset: 0, limit: 5` and then `offset: <total-1>, limit: 5`. Report the window to the user.

### Step 4 — Read through the messages SEQUENTIALLY

**This is the single most important rule in this skill. Do not violate it.**

Read the 1:1 DM file in chunks of 700 lines (larger chunks hit the Read tool's token limit). Use the **Read** tool with explicit `offset` and `limit`. Track your progress through line numbers. Then read each group chat file the same way.

**Do NOT use Grep to shortcut this.** On the original run, the first pass used grep patterns like `"parked|walking over|front door"` and missed at least 3 meetups that only became visible on a sequential read. The user caught it and explicitly said: **"read every message. if you did a grep based approach you need to do it again"** — and made me restart the read from where I'd started cheating. Don't make that mistake again. Sequential reads find meetups that grep misses because the evidence is often distributed across multiple messages with no single load-bearing keyword.

A message indicates a meetup when you see same-day logistics like:
- "omw" / "on my way" / "heading over" / "heading out"
- "parked in garage, walking over" / "just parked"
- "front door is unlocked" / "come in whenever"
- "here" / "i'm outside" / "i'm here"
- "get my parking pass ready"
- Next-day confirmations: "did you make it home safely last night?", "thanks for yesterday", "was fun last night"

A message does NOT indicate a meetup when:
- Only vague future plans are floated without a landing ("we should hang sometime")
- The plan is explicitly cancelled (e.g. "can't tonight, <reason>")
- One party says they're "too lazy today" and doesn't follow up

When in doubt, mark it as `tentative` rather than dropping it.

### Step 5 — Build the meetup list file

As you read, maintain `<work dir>/<friend>-chat/meetup-dates.md`. Use the **Write** tool to create it and the **Edit** tool to append to it (not Write — Write overwrites). Format each entry like:

```markdown
- **YYYY-MM-DD** — <one-line summary>; "<quoted message fragment>", "<another quoted fragment>"
```

Group entries under `## 2024`, `## 2025`, `## 2026` headers (whatever years the export covers). At the bottom, keep a `## Progress log` section tracking how much of each file has been read — this is what the user checks to verify you aren't skipping.

### Step 6 — Classify each meetup by tier

The template has **5 color slots** and a dim-green `tentative` slot. What the non-tentative slots mean is **your call as the agent** — decide based on what patterns you actually find in the data.

The template ships with these default tier names and CSS classes:

| CSS class    | Default color | Default label   |
|--------------|---------------|-----------------|
| `tier-duo`   | bright green  | (main tier)     |
| `tier-partner`| pink         | (secondary)     |
| `tier-third` | blue          | (tertiary)      |
| `tier-group` | purple        | (catch-all)     |
| `tier-duo-tent`| dim green   | tentative       |

But the taxonomy should emerge from the data. Common patterns the original run discovered:

- **By attendee composition**: most meetups were 1:1, a few included the friend's spouse, a few included a specific recurring third friend, and some were larger groups — so the tiers mapped naturally to duo / with-partner / with-third / group.
- Other possible taxonomies you might choose: **by activity type** (dinner, climbing, movies, coworking), **by location** (your place, their place, out somewhere), **by who traveled** (you drove, they drove, met somewhere). Pick whatever makes the graph most informative for this particular friendship.

If the `PARTNER` or `THIRD` values from Step 0 are populated, those are strong hints to use attendee-composition tiers. If they're both null, look for whatever other pattern dominates.

The `tentative` tier is special — it's about **confidence**, not category. Use it only when you're genuinely ~50/50 on whether a meetup actually happened (e.g. plans were discussed but no same-day confirmation was found). In practice this tier is usually empty.

Assign each date exactly one tier. Every date also gets:
- `who` — human-readable attendee list (includes the user and the friend)
- `text` — one-line description with a quoted fragment from the messages as evidence

When you've decided on your taxonomy, rename the CSS classes, legend labels, and stats labels in the template to match. The 5 color values themselves (`--tier-duo`, `--tier-partner`, `--tier-third`, `--tier-group`, `--tier-duo-tent`) are fine as-is unless you want different colors.

### Step 7 — Generate the HTML graph

Copy the template file bundled with this skill to the output directory:

```bash
cp <skill dir>/template.html <work dir>/<friend>-chat/meetup-graph.html
```

Then use the **Edit** tool on `meetup-graph.html` to:

1. Replace the `MEETUPS` object (search for `const MEETUPS = {`) with the actual meetup data. Each entry is:
   ```js
   "YYYY-MM-DD": { tier: "duo", who: "You, Friend", text: "<one-line summary with quoted evidence>" },
   ```
2. Replace the `YEARS` array with the actual years covered.
3. Replace the `DATA_START` and `DATA_END` constants with the first and last dates of the iMessage export window (from Step 3). Days outside this window are rendered gray to indicate "no data", not "no meetup".
4. Update the page `<title>`, `<h1>`, the subtitle, and the footer `code` block to reference the friend and the actual export filename.
5. Update the legend's `+ Partner` and `+ Third` labels to the actual `PARTNER` and `THIRD` names from Step 0 (e.g. `+ Alice`, `+ Bob`). If `PARTNER` is null, leave the legend swatch but change the label to `+ Partner` (generic). Same for `THIRD`.
6. Update the stats labels ("You + Friend", "with Partner", "with Third") in the `#stats` innerHTML block to use `FRIEND`, `PARTNER`, `THIRD` values.

Do NOT regenerate the entire file from scratch via Write — that burns hundreds of output tokens and risks typos in the ~650 lines of CSS/JS boilerplate. Edit only the data sections.

### Step 8 — Open the result

```bash
open <work dir>/<friend>-chat/meetup-graph.html
```

## Data schema reference

```js
const MEETUPS = {
  "YYYY-MM-DD": {
    tier: "duo" | "partner" | "third" | "group" | "tentative",
    who:  "Comma-separated attendee list (including the user and the friend)",
    text: "One-line description with where/why. Include a quoted phrase from the actual messages as evidence."
  },
  // ...
};
```

The `text` field is what shows up in the hover tooltip under the date and attendee list. Keep it to one sentence. Always include a quoted message fragment — that's how the user verifies you didn't hallucinate.

## Common pitfalls (all observed on the original run)

1. **Rust build failure.** Don't `cargo build` imessage-exporter. Use brew.
2. **FDA missing.** "unable to open database file" = Full Disk Access problem. Not a bug, not a retry condition. Stop and ask the user to grant it.
3. **Filter by display name.** `-t "<name>"` fails silently ("does not match any participants"). Must be the phone handle in E.164 format.
4. **Read chunk too large.** `limit: 2000` on a multi-megabyte chat file exceeds the Read tool's 10k-token cap. Use `limit: 700`.
5. **Grep shortcut.** Covered above. The user will catch it. Don't.
6. **Overwriting meetup-dates.md with Write.** Use Edit to append. Write clobbers everything you already wrote.
7. **Forgetting the "no data" range.** Days before the export start / after the export end must be visually distinct from "in-range but no meetup". If you skip this, the graph implies you know they didn't hang out on days you actually have no information about.
8. **Dropping tentative events.** If a plan landed but the evidence is weak, mark it `tentative` rather than omitting it. The user explicitly asked for the 50/50 tier.
9. **Confusing "proposed" with "happened".** "wanna hang tomorrow?" is not a meetup. You need a same-day or next-day confirmation that it actually happened.

## Example prompts that should trigger this skill

- "Can you make me a meetup graph of me and <friend>?"
- "Visualize how often I hang out with <friend>"
- "I want a contribution graph but for times we've met up in person"
- "Extract all the days we hung out from iMessage and plot them"

## Canonical user quotes (paraphrased for anonymity)

These capture the exact tone and expectations from the original run:

1. **Initial task** — "read through the messages, one block at a time, and write down, in a separate file, a list of all the dates for days where we hung out, or met up for some purpose. try to be accurate. it is a lot of information to go though, so be methodical, and not lazy. tell me if you need me to prompt you again, and how much you went through"

2. **When caught grep-ing** — "read every message. if you did a grep based approach you need to do it again"

3. **Graph request** — "can you make a contribution graph... except it lights up green the days where we hung out? if a plan is vague but you're 50-50 on whether it happened, it can be light green. when I hover over it should show me details on where/why we met up... or maybe use different colors depending on who you can confirm was there."

4. **Gray-out request** — "can you gray out the days for which you don't have data"

Together these tell you everything about the user's expectations: methodical sequential reading, a tentative tier for 50/50 plans, per-attendee colors, tooltips with evidence, and explicit visual distinction between "no data" and "no meetup".

## File layout the skill produces

```
<work dir>/<friend>-chat/
├── <friend>-export/
│   ├── +<phone>.txt                          # 1:1 DM (usually the biggest file)
│   ├── +<phone>, +<other>.txt                # group chats containing the friend
│   └── ...
├── meetup-dates.md                           # canonical list with progress log
└── meetup-graph.html                         # self-contained HTML, opens in browser
```

## Tools used (exactly)

- **AskUserQuestion** — one batched call in Step 0 to gather friend name, phone, partner name, third-friend name
- **Bash** — `brew install imessage-exporter`, the export command, `ls`, `open`
- **Read** — every `.txt` chunk, with explicit `offset`/`limit` (use 700-line chunks)
- **Write** — one-shot creation of `meetup-dates.md` (the template is copied via `cp`, not Write)
- **Edit** — incremental additions to `meetup-dates.md`, targeted rewrites of the `MEETUPS` object, `DATA_START`/`DATA_END`, title, legend, and stats blocks in the copied template
- **Glob** — finding all the `*.txt` files in the export dir

**Do not use Grep on the message files for meetup detection.** It is explicitly forbidden by the user's feedback on the original run.
