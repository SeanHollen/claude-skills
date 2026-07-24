---
name: agent-ship
description: Use when setting up a project's ship/deploy workflow, or when shipping a completed feature. One script (scripts/ship.sh) runs the gate, commits + pushes to GitHub, and deploys (DB migrations + updating what's served at the host/domain). This is the agent-managed remote-vibecoding setup — the human vibecodes from their phone and the agent (on a Raspberry Pi or VPS) owns version control and deployment. Triggers: ship, ship it, deploy, release, commit and push, staging, prod, set up deploy, cut a release.
---

# agent-ship — one script to ship a feature

## The setup this assumes (and why it's different)

Normal coding: the human sits at the keyboard, reviews the diff, runs the gate
(lint/tests) themselves, and runs the deploy themselves.

**This setup is different.** The human is **vibecoding from their phone**, talking to an
agent (Claude Code) running on a **Raspberry Pi or a VPS**. The human does NOT run gate
commands and does NOT run deployments — they can't, they're on a phone. So **the agent
owns version control and deployment.** Each project therefore needs ONE blessed entry
point the agent runs after finishing a feature, doing everything the human would
otherwise do at their desk: check, commit, push, deploy.

## The contract

Every project has ONE script — **`scripts/ship.sh`** — that the agent runs **after each
completed and verified feature**:

```
./scripts/ship.sh "<commit message>" [staging|prod]
```

It does three things, in order, and stops on the first failure:

1. **Gate** — run the project's checks (lint + format + types + tests). Refuse to ship red.
2. **Version control** — `git add -A`, commit with the given message, push to GitHub.
3. **Deploy** to the target — run **DB migrations** (if any), then **update what's served**
   at the host/domain (build + swap/restart).

One script. The **commit message is an argument.** The **target** (`staging`/`prod`) is an
optional second argument; a project with a single environment defaults to it.

## Rules

- **Never ship red.** If the gate fails, fix it — don't skip it, don't `git commit --no-verify`.
- **Idempotent migrations.** Re-running ship must be safe; schema changes run through
  migrations that can be applied twice without harm.
- **Never commit secrets or data.** `.env`, databases, and uploads stay gitignored.
- **The agent runs this, not the human.** Finishing a feature *means* running ship — the
  agent doesn't wait to be told each time. (The human may still say "ship it" explicitly.)
- **One environment is fine.** If only prod exists, wire only prod and error clearly when an
  unconfigured target is requested. Add `staging` later without changing the interface.
- The commit gets the agent's `Co-Authored-By:` trailer automatically.

## Setting it up in a new project

1. Copy `ship.template.sh` (next to this file) to `scripts/ship.sh`; `chmod +x` it.
2. Fill in the three project-specific functions:
   - `run_gate` — the check command (`npm run check`, `pytest -q`, `cargo test`, …).
   - `migrate <target>` — apply DB migrations to that environment (a no-op if there are none;
     say so out loud so it's clear migrations weren't silently skipped).
   - `serve <target>` — build + update what's served at that target's host/domain
     (rsync + restart a systemd service, swap a container, `vercel deploy --prod`, …).
3. List the valid targets (`prod`, plus `staging` if it exists).
4. Document `scripts/ship.sh` in the project's own CLAUDE.md as the single entry point, and
   keep the pure serve step (e.g. `scripts/deploy.sh`) callable on its own for re-deploys.

## Then, always

Once the script exists, **finishing a feature = running `scripts/ship.sh "<what changed>"`.**
That is the final step of every feature — the agent's equivalent of a human reviewing,
committing, and deploying from their desk.
