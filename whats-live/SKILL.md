---
name: whats-live
description: Summarize everything the user has built that is still accessible - every published Claude Artifact plus every app/site this machine is still hosting (Tailscale Serve/Funnel URLs, Cloudflare tunnels, domains, local dashboards), with a live up/down check. Use when the user asks "what have we built", "what's still live/hosted/running", "list my artifacts", "what apps are we hosting", "remind me what we worked on", or similar.
---

# What's live

Read-only. Never stop, unpublish or change anything from this skill; only report. Offer cleanup at the end if something looks dead or forgotten.

## 1. Gather (run both in parallel)

- **Artifacts:** `Artifact` tool, `action: "list"`, `limit: 200`, `scope: "mine"`. Each gives title, URL, last updated. If unavailable, report this gap and continue with local checks.
- **Hosted apps:** `~/.agents/skills/whats-live/hosted.py` prints JSON:
  - `exposed`: each Tailscale Serve / Funnel URL or Cloudflare tunnel, with backing systemd unit, project folder, and `status` (HTTP code from a live GET). Any HTTP code means it's up; 404 on a bare root is normal for apps with secret paths or API-only endpoints. `DOWN (...)` means broken.
  - `local_only`: services on 127.0.0.1 with no public/tailnet URL (only usable at the PC).
  - `domains`: Porkbun domains (`none` if none).

## 2. Enrich

Read and update `~/.config/agent-skills/notes.md` for project descriptions. Create it owner-only if missing. Never write inventory into the skill.
- Artifact source folders live in `~/code/artifacts/<name>/` (title is in each `index.html` `<title>`). Mark each artifact as backed up (has a local folder) or "no local copy". No local copy usually means it was made on another computer, which is fine; only flag it if it was made recently on this machine (then save its source per CLAUDE.md).
- Funnel = public internet (anyone with the link). Tailnet only = the user's devices only. Quick tunnels have changing URLs; the current whereami one is in `~/code/whereami/.url`.

## 3. Reply (phone-friendly)

Short sections, newest first within each:

1. **Hosted apps** - name, one-line what-it-is, access (public / tailnet / PC only), up/down. The URL on its own line, plain text (no backticks), so it's tappable.
2. **Background services** (no page to open) - one compact line each, only if they're web-facing or the user asked for everything.
3. **Claude Artifacts** - title, one-line what-it-is, last updated, link on its own line.
4. **Heads-up** (only if any): anything down, public Funnel exposure, quick tunnels, artifacts older than ~2 months that look like one-offs, folders in `~/code/artifacts` that were never published. Offer to clean up; don't do it.

Keep it scannable; no tables wider than a phone. If the user wants it as a page, publish it as an Artifact from `~/code/artifacts/whats-live/index.html` (republish to the same path to keep the URL).
