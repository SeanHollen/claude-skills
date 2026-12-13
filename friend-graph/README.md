# friend-graph

A Claude Code skill that reads your iMessage history with a specific friend, identifies every day you actually met up in person, and renders it as a GitHub-style contribution calendar.

![friend-graph output](./picture.png)

Claude reads your messages sequentially, tags every in-person meetup it can find evidence for, classifies them by whatever recurring patterns it discovers (who was there, what you did, etc.), and produces a single self-contained HTML file you can open in any browser.

Hover any lit cell to see the date, who was there, and a one-line description with quoted evidence from the actual messages.

## How it works

1. You say something like *"make me a friend graph of me and Alex"*
2. Claude asks for the friend's phone number (required for the iMessage export filter) and a few optional details
3. It exports the conversation using [`imessage-exporter`](https://github.com/ReagentX/imessage-exporter), then reads the entire chat history sequentially — every message, not keyword search
4. It identifies meetups from same-day logistics (*"parked, walking over"*, *"front door is unlocked"*, *"omw"*) and next-day confirmations (*"did you make it home safely?"*)
5. It classifies each meetup into color-coded tiers based on patterns it finds in the data — the agent decides the taxonomy, not the skill
6. It generates a self-contained HTML calendar (dark/light themes, responsive, no dependencies) and opens it in your browser

The graph grays out dates outside your iMessage export window so you can distinguish "no data" from "no meetup."

## Requirements

- **macOS** (iMessage database is macOS-only)
- **Full Disk Access** granted to your terminal app (System Settings → Privacy & Security → Full Disk Access)
- **[Homebrew](https://brew.sh)**
- **Claude Code** with this skill installed
- **The friend's phone number** in E.164 format (e.g. `+15551234567`)

## Installation

```bash
git clone https://github.com/<your-username>/friend-graph <your skills folder>/friend-graph
```

Or drop the folder manually into your Claude Code skills folder. Claude Code will auto-register it.

```
<your skills folder>/friend-graph/
├── SKILL.md        # Instructions Claude reads when the skill triggers
├── template.html   # Calendar template — copied and edited per run
└── README.md
```

## Usage

> "Make me a friend graph of me and Alex"
>
> "Visualize how often I hang out with [name]"
>
> "Extract all the days we hung out from iMessage and plot them"
>
> "I want a contribution graph but for in-person meetups"

Claude will ask you a few questions upfront (friend name, phone number, any recurring people worth tracking separately), then work through the export. A 2-year chat history takes ~10–20 minutes.

### Output

```
<work dir>/<friend>-chat/
├── <friend>-export/          # raw iMessage .txt files
├── meetup-dates.md           # human-readable meetup list with evidence
└── meetup-graph.html         # the calendar — open in any browser
```

## Privacy

Everything runs locally. Nothing is uploaded. The exported `.txt` files, the meetup list, and the HTML graph all stay on your machine.

The output HTML does contain short quoted message fragments as tooltip evidence. If you plan to share the graph, review `meetup-graph.html` first — quotes like *"front door is unlocked"* are fine in isolation but can feel invasive in bulk.

## Customization

The template has 5 color slots. The agent decides what they mean based on what it finds in your data — but you can always edit `template.html` directly:

- **Colors** — `--tier-*` CSS variables (separate dark/light mode values)
- **Cell size** — `--cell-size` (default `13px`) and `--cell-gap` (`3px`)
- **Tooltip format** — the `mouseenter` handler near the bottom of the `<script>` block

## Known limitations

- **macOS only** — iMessage database is macOS-specific
- **Text-only** — phone calls and FaceTime aren't in `chat.db`
- **Accuracy depends on how you coordinate** — if you always plan meetups via another app or in person, the skill has nothing to go on
- **Takes a while** — sequential reading of 50k+ lines is slow but necessary (grep-based shortcuts miss meetups)

## Credits

Visual design borrowed from [git-history-timeline](https://github.com/kibotu/git-history-timeline) by [@kibotu](https://github.com/kibotu). iMessage export via [`imessage-exporter`](https://github.com/ReagentX/imessage-exporter) by [@ReagentX](https://github.com/ReagentX).

## License

MIT
