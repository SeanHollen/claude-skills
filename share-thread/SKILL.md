---
name: share-thread
description: Give the user a public, live-updating, read-only link to a T3 Code conversation, like ChatGPT's share links. Use when the user says "share this", "share this thread/chat/conversation", "give me a share link", "make a link I can send", or "unshare this" / "stop sharing". Also for listing what's shared.
---

# Share a T3 thread

Tool: `share-thread` (`~/code/thread-share/share`). Use the returned URL.

- Share the current thread: `share-thread` (uses `$T3CODE_THREAD_ID`). Prints the link. Re-running gives the same link.
- Share another thread: `share-thread <thread id or app.t3.codes thread link>`.
- Stop sharing: `share-thread --off [thread]`. The link 404s right away.
- List: `share-thread --list`.

The page updates live and shows visible conversation text. Check for sensitive information before creating a public link.

## Steps
1. Run the command. If `systemctl --user is-active thread-share` isn't active, start it.
2. Reply short: the link on its own line (plain text, not a code block), near the bottom, plus one line saying it updates live and anyone with the link can read it, and "say unshare this to turn it off".
3. If the thread's visible text contains something that looks sensitive (passwords, API keys, addresses, account numbers), warn the user in one line before giving the link.

Links only work while this PC is on. Data: `~/code/thread-share/data/shares.json` (token → thread id).
