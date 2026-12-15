#!/usr/bin/env python3
"""List everything this machine is hosting: Tailscale Serve/Funnel URLs, Cloudflare
tunnels, domain sites, and the systemd user services behind them, with a live
HTTP check of each URL. Read-only."""
import json, os, re, subprocess, urllib.request, ssl

def sh(*a):
    try: return subprocess.run(a, capture_output=True, text=True, timeout=30).stdout
    except Exception: return ""

def port_owners():
    """local port -> pid, from ss."""
    out = {}
    for line in sh("ss", "-ltnpH").splitlines():
        m = re.search(r"(127\.0\.0\.1|0\.0\.0\.0|\*|\[::\]):(\d+)\s.*pid=(\d+)", line)
        if m: out[int(m.group(2))] = int(m.group(3))
    return out

def unit_of(pid):
    try:
        cg = open(f"/proc/{pid}/cgroup").read()
        m = re.search(r"/([^/]+\.service)", cg.split("app.slice/")[-1]) or re.search(r"/([^/]+\.service)\s*$", cg)
        return m.group(1) if m else None
    except Exception: return None

def unit_info(unit):
    if not unit: return {}
    p = sh("systemctl", "--user", "show", unit, "-p", "Description,WorkingDirectory,ActiveState,UnitFileState,ActiveEnterTimestamp")
    return dict(l.split("=", 1) for l in p.splitlines() if "=" in l)

def check(url):
    ctx = ssl.create_default_context()
    try:
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "whats-live"})
        with urllib.request.urlopen(req, timeout=8, context=ctx) as r: return str(r.status)
    except urllib.error.HTTPError as e: return str(e.code)  # 401/403/404 still means "up"
    except Exception as e: return "DOWN (" + type(e).__name__ + ")"

owners = port_owners()
rows = []

# Tailscale Serve / Funnel
try:
    st = json.loads(sh("tailscale", "serve", "status", "--json") or "{}")
except Exception: st = {}
funnel = st.get("AllowFunnel", {}) or {}
for hostport, web in (st.get("Web") or {}).items():
    for path, h in (web.get("Handlers") or {}).items():
        target = h.get("Proxy") or h.get("Path") or h.get("Text") or ""
        m = re.search(r":(\d+)", target); port = int(m.group(1)) if m else None
        host, _, p = hostport.rpartition(":")
        url = f"https://{host}" + ("" if p == "443" else f":{p}") + path
        rows.append(dict(kind="funnel (PUBLIC)" if funnel.get(hostport) else "tailnet only",
                         url=url, port=port))

# Cloudflare quick tunnels + named tunnel
for line in sh("ps", "-eo", "pid,args").splitlines():
    parts = line.split()
    if len(parts) > 2 and os.path.basename(parts[1]) == "cloudflared" and "tunnel" in parts:
        pid = int(parts[0]); m = re.search(r"--url\s+\S+:(\d+)", line)
        port = int(m.group(1)) if m else None
        u = unit_of(pid)
        url = "named tunnel (domain-agent)" if "run" in line.split() else "quick tunnel (URL changes on restart)"
        rows.append(dict(kind="cloudflare", url=url, port=port, unit_override=u))

# Domains
dl = sh(os.path.expanduser("~/code/domain-agent/domains.py"), "list").strip()
domains = dl if dl and dl != "[]" else "none"

# Fill in service info + health
seen_ports = set()
for r in rows:
    pid = owners.get(r["port"]) if r["port"] else None
    unit = r.pop("unit_override", None) or (unit_of(pid) if pid else None)
    info = unit_info(unit)
    r.update(unit=unit or "?", desc=info.get("Description", ""), dir=info.get("WorkingDirectory", "").lstrip("!"),
             enabled=info.get("UnitFileState", ""), since=info.get("ActiveEnterTimestamp", ""))
    r["status"] = check(r["url"]) if r["url"].startswith("http") else ("running" if info.get("ActiveState") == "active" else "?")
    if r["port"]: seen_ports.add(r["port"])

# Local-only web services (listening on 127.0.0.1, not exposed above)
local = []
for port, pid in sorted(owners.items()):
    if port in seen_ports: continue
    unit = unit_of(pid)
    if not unit or not unit.endswith(".service") or unit.startswith(("app-", "snap.", "dbus")): continue
    if "cloudflared" in sh("ps", "-o", "args=", "-p", str(pid)): continue  # tunnel metrics port
    info = unit_info(unit)
    local.append(dict(port=port, unit=unit, desc=info.get("Description", ""), dir=info.get("WorkingDirectory", "").lstrip("!")))

print(json.dumps(dict(exposed=rows, local_only=local, domains=domains), indent=1))
