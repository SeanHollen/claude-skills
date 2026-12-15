---
name: host-public
description: Host an app on Linux with systemd and Tailscale, with a private control page and a switch for public read-only sharing.
---

# Keep one stable sharing URL
Read local inventory from `~/.config/agent-skills/hosting.md` if present. Verify live routes with `tailscale serve status` and get the hostname from `tailscale status --json` (Self.DNSName without trailing dot). Use the same Funnel path on port 10000 before and after enabling sharing. Explain the port limit first. Keep the public listener closed by default.

# Host something from this machine

## Private administration
Cloudflare quick tunnels drop and come back with a new random URL, so they are **not** the default any more. For pretty much every "host this" request:
1. Run the app as a **systemd user service** bound to `127.0.0.1:<port>` (survives reboots, `Restart=on-failure`).
2. Use a tailnet-only Serve port for controls. Never share this URL publicly.



## Steps
1. **Pick a free app port** from 4300–4399: check `ss -ltn`. Bind to `127.0.0.1` only.
2. **Make it phone-friendly:** viewport meta with `viewport-fit=cover`, safe-area padding, `100dvh`, large tap targets, no hover-only interactions. Absolute paths like `/api/x` are fine, since each app gets the root of its own port.
3. **Serve a production build, not a dev server.** For Vite: `vite preview` with `preview: { host: '127.0.0.1', port: PORT, allowedHosts: true }` (Tailscale Serve sends `Host: <tailnet-host>`; dev servers with host checks need it allowed). A static site can use `npx serve -l tcp://127.0.0.1:PORT dist` or `python3 -m http.server --bind 127.0.0.1 PORT`.
4. **Write a systemd user unit** `~/.config/systemd/user/<name>.service`:
   ```ini
   [Unit]
   Description=<name> on 127.0.0.1:PORT
   [Service]
   WorkingDirectory=%h/code/<name>
   ExecStart=<absolute command>
   Restart=on-failure
   [Install]
   WantedBy=default.target
   ```
   Use absolute paths (`%h/...`, full path to node/npx/python: the unit doesn't get the user's shell PATH; `which node` to find it). Then `systemctl --user daemon-reload && systemctl --user enable --now <name>`. Linger is already on, so it runs without the user logged in.
5. Pick an unused private HTTPS port other than 10000. Run `tailscale serve --bg --https=<https-port> <app-port>`.
6. Verify the private page responds on the tailnet and public access is denied while off.
7. **Add the public toggle** (required for everything new, see the section below).
8. Report the URL, project path and service name. Update only the private inventory.

## Public toggle
Provide a compact on/off switch for each app.
- **Two listeners in the same service:** the private one (full page, tailnet-only on its own Serve port) and a **public one on a second local port** that serves a sanitized read-only copy. Strip everything operational from the public side: no machine IPs, logs, errors, spend, event logs, secrets or any control endpoints (POST returns 405). Cache heavy status for ~10 s. Build public output from an allow-list or by overwriting fields, then grep it for IPs, names, `$` amounts and paths.
- **A flag file** (for example `~/.local/share/<name>/public.on`). Present = public listener serves, absent = it returns 404 ("not shared right now"). Default **off** unless the user asked for public.
- **The switch is on the private page:** a small pill button at the top ("Public: on" green / "Public: off", tap to flip; plus a small "Copy link" button only while on), calling `GET/POST /api/public` on the private listener. Keep it compact: use a button. Hide it on the public copy.
- Share only the stable Funnel URL. Do not create alternate links.
- **Public route:** Funnel path on port 10000: `tailscale funnel --bg --https=10000 --set-path /<name> http://127.0.0.1:<public-port>`. Tailscale strips the path prefix, so give the public copy URLs prefixed with `/<name>/...`. The route stays configured; only the flag changes who can see it, so toggling never touches Tailscale.
- Never run `tailscale serve` on port 10000. It disables Funnel for other routes. Verify Funnel remains enabled.

## Manage
- Updates: rebuild; restart with `systemctl --user restart <name>` if the server doesn't pick up changes. The URL never changes.
- Stop: `systemctl --user disable --now <name>` and `tailscale serve --https=<https-port> off`.
- Logs: `journalctl --user -u <name> -n 50`.

## Temporary tunnel only if explicitly requested
Random `*.trycloudflare.com` address, no account, anyone with the URL can open it, and **the URL changes whenever the tunnel restarts** (it has dropped by itself before). Helper: `~/.agents/skills/host-public/scripts/tunnel.sh start PORT <project>/logs` (prints the URL; `list`, `stop PORT`). Vite/dev servers need `allowedHosts: true` or they return 403. For a link that keeps working, run the tunnel as a systemd service that restarts it, but the URL still changes on each restart.

## Gotchas learned the hard way
- `pkill -f <pattern>` run from the Bash tool can kill its own shell, because the pattern appears in the shell's command line. That gives exit 144. Use `systemctl --user stop`, `pgrep -x`, or kill by PID instead.
- Bash prints `[1]+ Done` for `setsid nohup … &` jobs right away. That's the fork returning, not the process dying. Check with `pgrep`.
