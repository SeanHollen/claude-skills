---
name: domains
description: Buy a domain name and host something from this Linux machine on it. Use when the user says "put this on a domain", "get a domain for this", "host this at <name>.com", "buy a domain", or asks whether a domain is available. Only when he explicitly asks for a domain; plain "host this" requests use host-public's systemd + Tailscale Serve setup instead. Covers checking/pricing names, getting the user's approval to spend money, buying via Porkbun's API, pointing DNS at Cloudflare, and serving the app through a permanent Cloudflare tunnel.
---

# Domains: buy one and host on it
If the required approval tool or hook is unavailable, stop before purchasing. Never substitute a shell command for approval.

Tool: `~/code/domain-agent/domains.py` (Python stdlib, run with `python3`). Keys in
`~/.local/share/domain-agent/secrets.env` (Porkbun API key/secret, Cloudflare token + account ID).
Registrar = **Porkbun** (pays from prepaid account credit). DNS + HTTPS + tunnel = **Cloudflare** (free).
One remotely-managed tunnel (`home-linux`, unit `domain-tunnel.service`) serves every hostname, so
nothing needs ports opened. Apps run as `site-<name>.service` systemd user units (linger is on: they survive reboots).

## Flow when the user says "put this on a domain"
1. **Pick names.** If the user gave a name, `domains.py check <name>`. Otherwise brainstorm 3-6 short names and
   `domains.py suggest <word>` / `check a.com b.dev ...`. Prefer cheap TLDs with sane renewal prices;
   flag anything whose renewal is much higher than year one. Premium names can't be bought via API.
   If the user only wants a subdomain of a domain he already owns (`domains.py status` / `list`), skip to step 5.
2. **Quote:** `domains.py quote <domain>` returns exact cost, renewal price, credit balance and the ORDER line.
   If `sufficient_funds` is false, tell the user the shortfall and the link https://porkbun.com/account/credit (he tops up; Claude never does).
3. **Ask the user** with **AskUserQuestion**. Show in the question/preceding text: domain, first-year cost,
   renewal price/yr (auto-renews from credit/card each year), credit balance, what it will host.
   The question text must contain the line verbatim: `ORDER domain <domain> years=1 max=$<cost>`
   (max = the quoted cost). Options: "Approve" (first) and "Don't buy".
   Warn about anything odd (renewal much higher than year one, odd TLD, typo-squatting a brand, etc.).
4. **Buy:** `domains.py buy <domain> --max-total <cost>`. The hook `~/.claude/hooks/domain-approval.py`
   only lets this through after the user pressed Approve (one use, 30 min). Report the order ID.
   If the result is unclear, run `domains.py list` before anything else. **Never retry a buy blindly.**
5. **DNS:** `domains.py setup-dns <domain>` (creates the Cloudflare zone, sets Porkbun nameservers to Cloudflare's).
6. **Run the app** on `127.0.0.1:<port>` (pick a free one, 4300-4399, check `ss -ltn`), production build, and make
   it permanent: `domains.py serve <name> <port> <dir> -- <command...>`
   (e.g. `-- npx vite preview --port 4310 --host 127.0.0.1`, or `-- npx serve -l tcp://127.0.0.1:4310 dist`).
   Dev servers with host checks need `allowedHosts: true` (Vite) or equivalent.
7. **Route:** `domains.py host <domain-or-subdomain> <port>` (both `example.com` and `www.example.com` if wanted).
8. **Verify:** `domains.py status <domain>` until the zone is `active` and `public_http` is 200. A new domain usually
   goes active within minutes, sometimes up to a few hours. Re-running `status` also nudges Cloudflare's activation check.
   Don't sit in a loop; if still pending, tell the user it'll come up on its own and check back later.
9. **Report** the https URL (first, tappable), the service name, port, and how to update/stop it.

## Rules
- Never buy without the AskUserQuestion approval above. Never call the Porkbun API except via `domains.py`,
  never add credit, never touch the approvals folder. The hook blocks these; don't try to get around it.
- Anything hosted is public. Don't host secrets/private data unless the user asks; offer Cloudflare Access if he wants a login wall.
- Removing a site: `domains.py unhost <host>`, `systemctl --user disable --now site-<name>`. Ask before deleting files.

## Other commands
`domains.py list` (domains in Porkbun), `status` (all), `doctor` (checks keys/permissions + credit balance), `unhost <host>`.
Logs: `journalctl --user -u domain-tunnel -n 50`, `journalctl --user -u site-<name> -n 50`. Purchase log: `~/.local/share/domain-agent/purchases.log`.
