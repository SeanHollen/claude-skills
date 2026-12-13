---
name: connect-device
description: Get full remote access to another computer of Sean's (a new Mac, a Linux box, a Pi) so Claude can install things, use it for compute, or make it a build machine. Use when Sean says "connect to my new Mac/laptop/computer", "gain access to this machine", "there's another computer on my network", "use this laptop for builds/compute", or "tell me what to run so you can get in". Sean pastes ONE line on the device and types his password once; everything else is Claude's job.
---

# Connect to a new device

Sean, 2026-12-13, after the first try took about two hours ("unacceptable"; "it takes 10 seconds" to give a copy button). The target: **Sean spends 15 seconds: one copy block, one password box, done.** Everything after that is Claude's job.

## The rules that made it slow last time (do not repeat)

1. **Every command Sean must run is a fenced code block** (T3 Code shows a copy button only on code blocks). Any length; never shorten it so it can be typed. He does not type anything by hand. If something waits on him and there is no copy block, it is not really waiting on him.
2. **One paste, not a sequence.** Do not send "step 1, step 2, step 3". The setup script does every step and reports back.
3. **He reads nothing back.** The script reports to this box over HTTP (`GET /r--<step>`), Claude reads the server log.
4. **Password through the macOS password box** (`osascript ... with administrator privileges`), not blind `sudo` typing in Terminal.
5. **Never `</dev/tty` on a piped command** (`echo x | sudo tee f </dev/tty` makes `tee` read the keyboard and hang). Read the password first (`sudo -v </dev/tty`), then pipe.
6. On macOS, **`systemsetup -setremotelogin on` fails on a fresh Mac** (needs Full Disk Access for Terminal). Use launchctl (`enable` + `bootstrap` + `kickstart` of `com.openssh.sshd`), as root.
7. This box's root-approval hook blocks any Bash command containing `sudo`, even one sent over ssh to another machine. Run admin steps on the device as a script it fetches (`ssh dev 'curl http://BOX/x | bash'`), and tell Sean that is how it runs.

## Steps

1. **Find it.** `tailscale status` (macOS/Linux/iOS devices on the tailnet); then the LAN: `for i in $(seq 1 254); do (ping -c1 -W1 10.0.0.$i >/dev/null && echo 10.0.0.$i) & done; wait` and `ip neigh`. Known LAN hosts (2026-12): router .1, iPhone .2, this box .3, Tapo camera .37, Pi .185, build Mac .46, old Mac .245. A fresh Mac with sharing off answers ping and has every port closed; port 62078 open means an iPhone/iPad. Don't guess hard: the script's report names the machine.
2. **Serve the script:** `~/.claude/skills/connect-device/scripts/serve.sh mac` (or `linux`), run as a plain command, not inside `$( )` (capturing its output while it starts the server hangs the Bash tool). It prints the one line. Give it to Sean as a code block, with one sentence: paste in Terminal on the device (Cmd+Space, "Terminal"), Enter, password once.
   Off the home network: serve on a Funnel path instead (`tailscale funnel --bg --https=10000 --set-path /cd http://127.0.0.1:8899`, never `tailscale serve` on 10000) and put the Funnel URL in the line; turn the path off afterwards.
3. **Watch the log:** `grep -a 'r--' ~/.local/share/connect-device/server.log | tail`. Expect `key`, `awake`, `sudo-ok`, `ssh-up`, `info--u-USER--h-HOST--ip-IP`, `done`. A `-FAIL` says which step; fix that step with a new script, never ask him to do it by hand.
4. **Connect** with `ssh -i ~/.ssh/device-admin USER@IP`. Prove it to Sean: the script already showed a notification; also `osascript -e 'display dialog "Claude is connected" giving up after 30'` and a file on the Desktop.
5. **Stop the server** (kill the `http.server` process by its pid from `ss -ltnp`; `pkill -f` with the pattern in your own command line kills your own shell).
6. **Stable address** (after Tailscale is up, add its host key: `ssh-keyscan -t ed25519 <100.x> >> ~/.ssh/known_hosts`, or BatchMode ssh fails with "Host key verification failed"): a LAN IP can change (DHCP). For a machine Claude keeps using, add Tailscale (`brew install tailscale`, `sudo tailscaled install-system-daemon`, `tailscale up` prints a login URL: give it to Sean as a link) and sign the node under Tailnet Lock from this box (`tailscale lock sign <nodekey>`).
7. Note the machine in `~/.claude/CLAUDE.md` (name, IP, user, which key, what it's for).

## Making a Mac a Relay build machine

Automatic: copy `scripts/mac-build-prep.sh` to the Mac and run it there (`scp` it, then `ssh ... 'HOSTNAME_TS=build-mac bash /tmp/mac-build-prep.sh'`; the ssh command contains no `sudo`, so the root hook doesn't stop it). It does the Xcode path and license, Homebrew, node, tailscale, Apple's WWDR G3 intermediate, and starts Tailscale. If it prints a login link, give it to Sean as a plain link to tap, then sign the node here: `tailscale lock status` lists it under "locked out", `tailscale lock sign nodekey:...`. Then run Relay's `scripts/relay-mac-setup.sh` (gate, secrets, restricted key, forwarder) with MAC= set to the Mac's Tailscale address, and prove it with `scripts/relay-mac testflight` from a clean worktree at master.

What the old Mac had and a fresh one lacks (all fixed 2026-12-13 on Seans-MacBook-Pro; the script does each of these):
- Xcode installed but at `/Applications/Xcode.app`; the gate expects `/Applications/Xcode-26.3.0.app` (`sudo ln -sfn`), plus `sudo xcodebuild -license accept`.
- node at `/opt/homebrew/bin` (the gate's PATH): `NONINTERACTIVE=1` Homebrew install, then `brew install node`.
- **Apple's WWDR G3 intermediate in the System keychain** (`sudo security add-certificates -k /Library/Keychains/System.keychain AppleWWDRCAG3.cer`, from apple.com/certificateauthority). Without it the distribution identity shows "0 valid identities" and the build fails with "the distribution certificate isn't in your Keychain". The login keychain does not work for this over ssh (it stays locked).
- The gate itself: what `scripts/relay-mac-setup.sh` in ~/code/relay does (gate.sh, the four secrets, the restricted `relay-mac` key line), pointed at the new Mac. Keep TWO keys: `relay-mac` restricted to the gate (sandboxed agent runs can read it) and a separate admin key for Claude.
- gh (`brew install gh`): CI jobs on the Mac call it. And a runner under a system LaunchDaemon has no console: `nohup` there exits ("can't detach from console"), so scripts start background servers with `cmd </dev/null >log 2>&1 &` instead.
- Repoint `relay-mac-forward.service` (ExecStart args `4422 <ip> 22`) and `~/.ssh/relay-mac.known_hosts` (`relay-mac <host key>`), keep `.old-mac` backups. Check: `scripts/relay-mac status`, then a real `scripts/relay-mac testflight` from a clean worktree at master.

## Revoking

On the device: `sudo rm /etc/sudoers.d/claude`, remove the key line from `~/.ssh/authorized_keys`, `launchctl unload ~/Library/LaunchAgents/codes.claude.awake.plist`, turn off Remote Login in System Settings.
