#!/bin/bash
# connect-device: give the Linux box full access to this Mac. The user pastes ONE line; macOS shows ONE normal password box.
# Placeholders __BOX__ (ip:port of the Linux box) and __KEY__ (an admin public key) are filled in by serve.sh.
# Reports each step to http://__BOX__/r--<step> so the agent reads progress from the server log; the user reads nothing back.
set +e
BOX=__BOX__
KEY='__KEY__'
U=$(whoami)
ping() { curl -s --max-time 5 "http://$BOX/r--$1" >/dev/null 2>&1; }
ping start
# 1. The agent's key (no admin needed)
mkdir -p ~/.ssh && chmod 700 ~/.ssh
grep -qF "$KEY" ~/.ssh/authorized_keys 2>/dev/null || echo "$KEY" >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys; ping key
# 2. never sleep (no admin needed): a per-user agent running caffeinate, relaunched at login
mkdir -p ~/Library/LaunchAgents
cat > ~/Library/LaunchAgents/codes.claude.awake.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>codes.claude.awake</string>
<key>ProgramArguments</key><array><string>/usr/bin/caffeinate</string><string>-dimsu</string></array>
<key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
</dict></plist>
PLIST
launchctl unload ~/Library/LaunchAgents/codes.claude.awake.plist 2>/dev/null
launchctl load ~/Library/LaunchAgents/codes.claude.awake.plist 2>/dev/null; ping awake
# 3. everything that needs admin, in ONE macOS password box (osascript, not sudo: visible, no blind typing, works even
#    if sudo is broken). Passwordless sudo (checked with visudo first), Remote Login via launchctl (systemsetup needs Full
#    Disk Access and fails on a fresh Mac), and system sleep off.
printf '%s ALL=(ALL) NOPASSWD: ALL\n' "$U" > /tmp/cd-sudoers
echo "A Mac password box will pop up. Type your password there and click OK."
osascript -e 'do shell script "/usr/sbin/visudo -cf /tmp/cd-sudoers && /usr/bin/install -m 440 -o root -g wheel /tmp/cd-sudoers /etc/sudoers.d/claude; launchctl enable system/com.openssh.sshd; launchctl bootstrap system /System/Library/LaunchDaemons/ssh.plist 2>/dev/null; launchctl kickstart -k system/com.openssh.sshd; pmset -a sleep 0 disablesleep 1" with administrator privileges' >/dev/null 2>&1
rm -f /tmp/cd-sudoers
sudo -k 2>/dev/null
if sudo -n true 2>/dev/null; then ping sudo-ok; else ping sudo-FAIL; fi
if (echo >/dev/tcp/127.0.0.1/22) 2>/dev/null; then ping ssh-up; else ping ssh-FAIL; fi
IP=$(ipconfig getifaddr en0 2>/dev/null); [ -z "$IP" ] && IP=$(ipconfig getifaddr en1 2>/dev/null)
H=$(hostname); ping "info--u-$U--h-${H// /_}--ip-$IP"
osascript -e 'display notification "Claude is connected to this Mac." with title "Claude"' 2>/dev/null
ping done
echo
echo "Done. Claude is connected and will take it from here."
