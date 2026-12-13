"""Design Tuner: stdlib HTTP server on 127.0.0.1:4440.

Served at <DT_BASE_URL><name>/, e.g. behind a Tailscale Funnel path /tuner
(Tailscale strips the prefix). One URL per tuner; who can open it is decided here:

- The owner's tailnet devices carry Tailscale's Tailscale-User-Login header (Funnel
  strips a spoofed one). They get the tuner, Save (which runs DT_SEND_CMD to message the
  agent thread that made the tuner) and the public switch.
- Anyone else: 404 unless that tuner's public flag is on; then the page only
  (preview + controls + Copy). No save, no switch, no listing.

Tuners live in tuners/<name>/: tuner.json + variants/<id>.html.
Run: python3 server.py   (e.g. as a systemd user service)

Settings (environment variables):
  DT_PORT      port on 127.0.0.1 (default 4440)
  DT_BASE_URL  public URL prefix of the tuners, ending in /tuner/ (required for links in messages)
  DT_TUNERS    folder holding the tuners (default: ./tuners next to this file)
  DT_STATE     folder for public flags, cookie secret, access log (default ~/.local/share/design-tuner)
  DT_SEND_CMD  command that posts a message to an agent thread; the thread id and the message are
               appended as the last two arguments (default: "t3 thread send", T3 Code's CLI)
"""

import hashlib
import hmac
import json
import os
import re
import shlex
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


PORT = int(os.environ.get("DT_PORT", "4440"))
HERE = Path(__file__).resolve().parent
APP = HERE / "app" / "index.html"
TUNERS = Path(os.environ.get("DT_TUNERS") or HERE / "tuners").expanduser()
STATE = Path(os.environ.get("DT_STATE") or Path.home() / ".local/share/design-tuner").expanduser()
BASE_URL = os.environ.get("DT_BASE_URL", "http://127.0.0.1:4440/tuner/")
SEND_CMD = shlex.split(os.environ.get("DT_SEND_CMD") or f"{Path.home() / '.t3/bin/t3'} thread send")
NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
VID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
MAX_BODY = 64_000

# Shown to anyone the server doesn't know. It checks again by itself every 4 s, so a phone whose Tailscale was still
# connecting gets the page without a reload (user feedback: first open showed only "isn't shared", a dead end).
NOT_SHARED = b"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta http-equiv=refresh content=4><title>Private page</title><body style="font:16px/1.45 system-ui;padding:24px;max-width:480px">
<p><b>This page is private.</b></p><p>If it is yours: make sure Tailscale is connected on this device. This screen checks again by itself every few seconds and opens the page as soon as the device is recognised.</p></body>"""

_last_send: dict = {}


def owner_token() -> str:
    f = STATE / "cookie-secret"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as w:
            w.write(os.urandom(32))
    return hmac.new(f.read_bytes(), b"owner", hashlib.sha256).hexdigest()


def cookie_owner(h: BaseHTTPRequestHandler) -> bool:
    for part in (h.headers.get("Cookie") or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == "dt_owner" and hmac.compare_digest(v, owner_token()):
            return True
    return False


def is_owner(h: BaseHTTPRequestHandler) -> bool:
    # A tailnet device (Tailscale's header; Funnel strips a spoofed one), or a browser that was once seen as one: it
    # keeps a cookie, so the same link still opens fully when that browser later comes in over the public side.
    return bool(h.headers.get("Tailscale-User-Login")) or cookie_owner(h)


def access_log(h: BaseHTTPRequestHandler, code: int) -> None:
    who = "tailnet" if h.headers.get("Tailscale-User-Login") else "cookie" if cookie_owner(h) else "public"
    try:
        with open(STATE / "access.log", "a") as f:
            f.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {code} {who} {h.command} {h.path[:120]} | {(h.headers.get('User-Agent') or '')[:120]}\n")
    except OSError:
        pass


def flag(name: str) -> Path:
    return STATE / "public" / name


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def load_spec(name: str):
    p = TUNERS / name / "tuner.json"
    if not p.is_file():
        return None
    return json.loads(p.read_text())


def fmt_value(c: dict, v) -> str:
    t = c.get("type")
    if t == "range":
        return f"{v}{c.get('unit', '')}"
    if t == "toggle":
        return "on" if v else "off"
    if t in ("select", "segment"):
        for o in c.get("options", []):
            if o.get("value") == v:
                return f"{v} ({o.get('label')})"
    return json.dumps(v) if t == "text" else str(v)


def build_message(name: str, spec: dict, body: dict) -> str:
    variants = spec.get("variants") or []
    vid = body.get("variant")
    var = next((x for x in variants if x.get("id") == vid), variants[0] if variants else {})
    groups = var.get("groups") or spec.get("groups") or []
    controls = [c for g in groups for c in g.get("controls", [])]
    values = body.get("values") or {}
    changed = set(body.get("changed") or [])
    lines = []
    for c in controls:  # only what the user changed; everything else stays as the real code has it
        cid = c.get("id")
        if cid in values and cid in changed:
            lines.append(f"- {cid} ({c.get('label', cid)}): {fmt_value(c, c.get('value'))} -> {fmt_value(c, values[cid])}")
    note = str(body.get("note") or "").strip()[:2000]
    parts = [
        f"[Automatic message from the design tuner] The user tapped Save on \"{spec.get('title', name)}\" ({BASE_URL}{name}/).",
    ]
    if len(variants) > 1:
        parts.append(f"Chosen option: {var.get('label', vid)} (variant id {vid}).")
    parts.append(("Changed (everything else unchanged):\n" + "\n".join(lines)) if lines else "No values changed.")
    if note:
        parts.append("The user's note: " + note)
    parts.append(f"Full payload: {TUNERS / name / 'saved.json'}. Apply these exactly to the real code (mapping in tuner.json \"target\"), using the design-tuner skill.")
    return "\n\n".join(parts)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code: int, body: bytes, ctype="text/html; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if self.headers.get("Tailscale-User-Login"):
            self.send_header("Set-Cookie", f"dt_owner={owner_token()}; Path=/tuner; Max-Age=31536000; Secure; HttpOnly; SameSite=Lax")
        self.end_headers()
        access_log(self, code)
        if self.command != "HEAD":
            self.wfile.write(body)

    def route(self):
        path = self.path.split("?", 1)[0]
        parts = [p for p in path.split("/") if p]
        return path, parts

    def can_view(self, name: str) -> bool:
        return is_owner(self) or flag(name).exists()

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path, parts = self.route()
        owner = is_owner(self)
        if not parts:
            if not owner:
                return self.send(404, NOT_SHARED)
            names = sorted(p.name for p in TUNERS.iterdir() if (p / "tuner.json").is_file()) if TUNERS.is_dir() else []
            items = "".join(
                f'<li><a href="/tuner/{n}/">{n}</a>{" (public)" if flag(n).exists() else ""}</li>' for n in names
            )
            page = f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Design tuners</title><body style="font:16px system-ui;padding:16px;max-width:600px;margin:auto"><h1 style="font-size:20px">Design tuners</h1><ul style="line-height:2">{items or "<li>None yet</li>"}</ul></body>"""
            return self.send(200, page.encode())
        name = parts[0]
        if not NAME.match(name) or load_spec(name) is None or not self.can_view(name):
            return self.send(404, NOT_SHARED)
        rest = parts[1:]
        if not rest:
            if not path.endswith("/"):
                self.send_response(301)
                self.send_header("Location", f"/tuner/{name}/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            return self.send(200, APP.read_bytes())
        if rest == ["tuner.json"]:
            spec = load_spec(name)
            out = {k: spec.get(k) for k in ("title", "subtitle", "groups", "variants")}
            out["owner"] = owner
            if owner:
                out["public"] = flag(name).exists()
                out["url"] = f"{BASE_URL}{name}/"
            return self.send(200, json.dumps(out).encode(), "application/json")
        if len(rest) == 2 and rest[0] == "variants" and rest[1].endswith(".html") and VID.match(rest[1][:-5]):
            f = TUNERS / name / "variants" / rest[1]
            if f.is_file():
                return self.send(200, f.read_bytes())
        return self.send(404, NOT_SHARED)

    def do_POST(self):
        path, parts = self.route()
        if len(parts) != 3 or parts[1] != "api" or not is_owner(self):
            return self.send(404, NOT_SHARED)
        name, action = parts[0], parts[2]
        spec = load_spec(name) if NAME.match(name) else None
        if spec is None:
            return self.send(404, NOT_SHARED)
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            return self.send(413, b"too big", "text/plain")
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self.send(400, b"bad json", "text/plain")
        if action == "public":
            f = flag(name)
            if bool(body.get("public")):
                f.parent.mkdir(parents=True, exist_ok=True)
                f.touch()
            elif f.exists():
                f.unlink()
            return self.send(200, json.dumps({"public": f.exists(), "url": f"{BASE_URL}{name}/"}).encode(), "application/json")
        if action == "send":
            now = time.time()
            if now - _last_send.get(name, 0) < 3:
                return self.send(429, json.dumps({"error": "Wait a moment and try again."}).encode(), "application/json")
            _last_send[name] = now
            body["savedAt"] = datetime.now(timezone.utc).isoformat()
            write_atomic(TUNERS / name / "saved.json", json.dumps(body, indent=2).encode())
            with open(TUNERS / name / "history.jsonl", "a") as h:
                h.write(json.dumps(body) + "\n")
            thread = str(spec.get("thread") or "")
            if not thread:
                return self.send(200, json.dumps({"saved": True, "sent": False, "error": "This tuner has no thread to send to."}).encode(), "application/json")
            try:
                r = subprocess.run([*SEND_CMD, thread, build_message(name, spec, body)],
                                   capture_output=True, text=True, timeout=30)
                ok = r.returncode == 0
                err = "" if ok else (r.stderr or r.stdout).strip()[-300:]
            except (OSError, subprocess.TimeoutExpired) as e:
                ok, err = False, str(e)[-300:]
            return self.send(200, json.dumps({"saved": True, "sent": ok, "error": err}).encode(), "application/json")
        return self.send(404, NOT_SHARED)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
