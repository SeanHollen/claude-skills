#!/bin/bash
# connect-device: give the Linux box full access to another Linux machine (a Pi, a VPS reached by its own shell, a laptop).
# Placeholders __BOX__ and __KEY__ are filled in by serve.sh. One password prompt (sudo), then passwordless sudo.
set +e
BOX=__BOX__
KEY='__KEY__'
U=$(whoami)
ping() { curl -s --max-time 5 "http://$BOX/r--$1" >/dev/null 2>&1; }
ping start
mkdir -p ~/.ssh && chmod 700 ~/.ssh
grep -qF "$KEY" ~/.ssh/authorized_keys 2>/dev/null || echo "$KEY" >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys; ping key
echo "Enter your password once (invisible as you type is normal):"
# sudo -v reads the password from the terminal FIRST; the write below then uses the cached login. Never put </dev/tty on a
# piped command: it steals the pipe's input and the command waits for typing (2026-12-13 bug).
sudo -v </dev/tty
printf '%s ALL=(ALL) NOPASSWD: ALL\n' "$U" > /tmp/cd-sudoers
sudo visudo -cf /tmp/cd-sudoers && sudo install -m 440 -o root -g root /tmp/cd-sudoers /etc/sudoers.d/claude
rm -f /tmp/cd-sudoers
sudo systemctl enable --now ssh 2>/dev/null || sudo systemctl enable --now sshd 2>/dev/null
sudo -k; if sudo -n true 2>/dev/null; then ping sudo-ok; else ping sudo-FAIL; fi
IP=$(hostname -I 2>/dev/null | awk '{print $1}'); ping "info--u-$U--h-$(hostname)--ip-$IP"
ping done
echo "Done. Claude is connected and will take it from here."
