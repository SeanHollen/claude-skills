#!/bin/bash
# connect-device: make a connected Mac ready for Xcode builds. The agent runs this ON the Mac after mac-setup.sh (needs the
# passwordless root access that script grants):  scp it over, then  ssh -i ~/.ssh/device-admin USER@IP 'XCODE_LINK=/Applications/Xcode-X.Y.Z.app bash /tmp/mac-build-prep.sh'
# XCODE_LINK (optional): the versioned Xcode path your build gate expects; the installed Xcode is symlinked to it.
# HOSTNAME_TS (optional): the Tailscale hostname to use.
# Prints DONE lines per step and, at the end, a Tailscale login link for the user (or "tailscale: up <ip>").
set +e
B=/opt/homebrew/bin
say() { echo "== $*"; }
sudo -n true 2>/dev/null || { echo "FAIL: no passwordless sudo (run mac-setup.sh first)"; exit 1; }
# Xcode: build gates often expect a versioned path (XCODE_LINK)
X=$(ls -d /Applications/Xcode*.app 2>/dev/null | head -1)
[ -n "$X" ] || { echo "FAIL: no Xcode in /Applications (install it from the App Store or xcodes, then rerun)"; exit 1; }
[ -z "$XCODE_LINK" ] || [ -e "$XCODE_LINK" ] || sudo ln -sfn "$X" "$XCODE_LINK"
sudo xcodebuild -license accept 2>/dev/null; sudo xcodebuild -runFirstLaunch >/dev/null 2>&1; say "DONE xcode ($X)"
# Homebrew, node, tailscale
[ -x $B/brew ] || NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" </dev/null >/tmp/cd-brew.log 2>&1
[ -x $B/node ] || $B/brew install node </dev/null >/tmp/cd-node.log 2>&1
[ -x $B/tailscale ] || $B/brew install tailscale </dev/null >/tmp/cd-ts.log 2>&1
[ -x $B/gh ] || $B/brew install gh </dev/null >/tmp/cd-gh.log 2>&1  # (CI jobs on the Mac may call gh with their own token)
say "DONE node $($B/node -v 2>/dev/null || echo MISSING)"
# Apple's WWDR G3 intermediate in the System keychain (without it: "0 valid identities", the build can't sign)
curl -fsSL -o /tmp/AppleWWDRCAG3.cer https://www.apple.com/certificateauthority/AppleWWDRCAG3.cer \
  && sudo security add-certificates -k /Library/Keychains/System.keychain /tmp/AppleWWDRCAG3.cer 2>/dev/null
say "DONE wwdr-g3"
# Tailscale as a system daemon (runs with nobody logged in); prints a login link the first time
sudo $B/tailscaled install-system-daemon >/dev/null 2>&1; sleep 3
if $B/tailscale ip -4 >/dev/null 2>&1; then say "tailscale: up $($B/tailscale ip -4)"
else sudo $B/tailscale up --hostname="${HOSTNAME_TS:-build-mac}" --timeout=15s >/tmp/cd-ts-up.log 2>&1
  say "tailscale login link: $(grep -oE 'https://login.tailscale.com/[^ ]+' /tmp/cd-ts-up.log | head -1)"; fi
