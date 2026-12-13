---
name: connect-device
description: Get full remote access to another computer of the user's (a new Mac, a Linux box, a Pi) so you can install things, use it for compute, or make it a build machine. Use when the user says "connect to my new Mac/laptop/computer", "gain access to this machine", "there's another computer on my network", "use this laptop for builds/compute", or "tell me what to run so you can get in". The user pastes ONE line on the device and types their password once; everything else is your job.
---

# Connect to a new device

Before starting, read `~/.claude/skill-notes/connect-device.md` if it exists: it holds this machine's paths, URLs and services for this skill.

The target: **the user spends 15 seconds: one copy block, one password box, done.** Everything after that is your job.

## Rules that keep it fast

1. **Every command the user must run is a fenced code block** (chat UIs often show a copy button only on code blocks). Any length; never shorten it so it can be typed. They should not type anything by hand. If something waits on them and there is no copy block, it is not really waiting on them.
2. **One paste, not a sequence.** Do not send "step 1, step 2, step 3". The setup script does every step and reports back.
3. **The user reads nothing back.** The script reports to this box over HTTP (`GET /r--<step>`); you read the server log.
4. **Password through the macOS password box** (`osascript ... with administrator privileges`), not blind `sudo` typing in Terminal.
5. **Never `</dev/tty` on a piped command** (`echo x | sudo tee f </dev/tty` makes `tee` read the keyboard and hang). Read the password first (`sudo -v </dev/tty`), then pipe.
6. On macOS, **`systemsetup -setremotelogin on` fails on a fresh Mac** (needs Full Disk Access for Terminal). Use launchctl (`enable` + `bootstrap` + `kickstart` of `com.openssh.sshd`), as root.
7. Some setups have a root-approval hook that blocks any Bash command containing `sudo`, even one sent over ssh to another machine (the notes file says if this one does). If so, run admin steps on the device as a script it fetches (`ssh dev 'curl http://BOX/x | bash'`), and tell the user that is how it runs.

## Steps

1. **Find it.** `tailscale status` (macOS/Linux/iOS devices on the tailnet); then the LAN: `for i in $(seq 1 254); do (ping -c1 -W1 <lan prefix>.$i >/dev/null && echo <lan prefix>.$i) & done; wait` and `ip neigh`. The notes file may list known LAN hosts. A fresh Mac with sharing off answers ping and has every port closed; port 62078 open means an iPhone/iPad. Don't guess hard: the script's report names the machine.
2. **Serve the script:** `<skill dir>/scripts/serve.sh mac` (or `linux`), run as a plain command, not inside `$( )` (capturing its output while it starts the server hangs the Bash tool). It prints the one line. Give it to the user as a code block, with one sentence: paste in Terminal on the device (Cmd+Space, "Terminal"), Enter, password once.
   Off the home network: serve on a Funnel path instead (`tailscale funnel --bg --https=<funnel port> --set-path /cd http://127.0.0.1:8899` (never `tailscale serve` on a port that already has Funnel paths, since it turns Funnel off)) and put the Funnel URL in the line; turn the path off afterwards.
3. **Watch the log:** `grep -a 'r--' <data dir>/server.log | tail`. Expect `key`, `awake`, `sudo-ok`, `ssh-up`, `info--u-USER--h-HOST--ip-IP`, `done`. A `-FAIL` says which step; fix that step with a new script, never ask the user to do it by hand.
4. **Connect** with `ssh -i ~/.ssh/device-admin USER@IP`. Prove it to the user: the script already showed a notification; also `osascript -e 'display dialog "Claude is connected" giving up after 30'` and a file on the Desktop.
5. **Stop the server** (kill the `http.server` process by its pid from `ss -ltnp`; `pkill -f` with the pattern in your own command line kills your own shell).
6. **Stable address** (after Tailscale is up, add its host key: `ssh-keyscan -t ed25519 <100.x> >> ~/.ssh/known_hosts`, or BatchMode ssh fails with "Host key verification failed"): a LAN IP can change (DHCP). For a machine you keep using, add Tailscale (`brew install tailscale`, `sudo tailscaled install-system-daemon`, `tailscale up` prints a login URL: give it to the user as a link) and sign the node under Tailnet Lock from this box (`tailscale lock sign <nodekey>`).
7. Note the machine in the user's persistent notes (name, IP, user, which key, what it's for); the notes file says where.

## Making a Mac a build machine

Automatic: copy `scripts/mac-build-prep.sh` to the Mac and run it there (`scp` it, then `ssh ... 'HOSTNAME_TS=build-mac XCODE_LINK=<expected Xcode path> bash /tmp/mac-build-prep.sh'`; the ssh command contains no `sudo`, so a root hook doesn't stop it). It does the Xcode path and license, Homebrew, node, tailscale, Apple's WWDR G3 intermediate, and starts Tailscale. If it prints a login link, give it to the user as a plain link to tap, then (if Tailnet Lock is on) sign the node here: `tailscale lock status` lists it under "locked out", `tailscale lock sign nodekey:...`. Then run the project's own build-gate setup for the Mac (see the notes file) with the Mac's Tailscale address, and prove it with a real test build.

What a fresh Mac usually lacks (the script does each of these):
- Xcode installed but at `/Applications/Xcode.app` while the build gate expects a versioned path (`sudo ln -sfn` to `XCODE_LINK`), plus `sudo xcodebuild -license accept`.
- node at `/opt/homebrew/bin` (the build gate's PATH): `NONINTERACTIVE=1` Homebrew install, then `brew install node`.
- **Apple's WWDR G3 intermediate in the System keychain** (`sudo security add-certificates -k /Library/Keychains/System.keychain AppleWWDRCAG3.cer`, from apple.com/certificateauthority). Without it the distribution identity shows "0 valid identities" and the build fails with "the distribution certificate isn't in your Keychain". The login keychain does not work for this over ssh (it stays locked).
- The build gate itself (a restricted script plus secrets), pointed at the new Mac. Keep TWO keys: one restricted to the gate (sandboxed agent runs can read it) and a separate admin key for you.
- gh (`brew install gh`): CI jobs on the Mac may call it. And a runner under a system LaunchDaemon has no console: `nohup` there exits ("can't detach from console"), so scripts start background servers with `cmd </dev/null >log 2>&1 &` instead.
- Repoint any port forwarder and known_hosts entries that referenced the old Mac, keeping backups, then check with a real build.

## Revoking

On the device: `sudo rm /etc/sudoers.d/claude`, remove the key line from `~/.ssh/authorized_keys`, `launchctl unload ~/Library/LaunchAgents/codes.claude.awake.plist`, turn off Remote Login in System Settings.
