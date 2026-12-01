#!/usr/bin/env python3
"""
Read-only backup of a published platform: fetches business data over HTTP and
downloads every uploaded file body into <workspace>/backups/live-backup-<timestamp>/.
Each run creates an independent snapshot; existing snapshots are never overwritten.

Usage:
    python backup-online.py

Notes:
    - GET endpoints only; this tool never writes to the live site.
    - Requires an admin account; defaults can be overridden by environment variables.
    - This is a business-data export, not a raw database image. Use it as a
      reference for manual comparison or reconstruction.

Environment variables: BACKUP_HOST / BACKUP_SHARE / BACKUP_USER / BACKUP_PASSWORD /
BACKUP_WORKSPACE. Or configure them centrally in scripts/publish.config.
"""
import http.client
import json
import os
import ssl
import sys
from datetime import datetime

# All project values can be overridden by environment variables; otherwise read publish.config.
_CONFIG = {}
_cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "publish.config")
if os.path.exists(_cfg):
    for _line in open(_cfg, encoding="utf-8"):
        _line = _line.strip()
        if _line and "=" in _line and not _line.startswith("#"):
            _k, _v = _line.split("=", 1)
            _CONFIG[_k.strip()] = _v.strip()

HOST = os.environ.get("BACKUP_HOST") or _CONFIG.get("HOST") or ""
SHARE = os.environ.get("BACKUP_SHARE") or _CONFIG.get("SHARE") or ""
USER = os.environ.get("BACKUP_USER") or _CONFIG.get("USER") or "admin"
PASSWORD = os.environ.get("BACKUP_PASSWORD") or _CONFIG.get("PASSWORD") or "admin123"
WORKSPACE = os.environ.get("BACKUP_WORKSPACE") or _CONFIG.get("WORKSPACE") or os.getcwd()
ROOT = WORKSPACE
if not HOST:
    raise SystemExit("Missing HOST: set BACKUP_HOST or write HOST=<domain> in publish.config")
CTX = ssl.create_default_context()
ORIGIN = "https://" + HOST

# Read-only endpoints; each is saved to its own JSON, failures do not stop the rest.
ENDPOINTS = {
    "bootstrap": "/api/bootstrap",
    "monitoring": "/api/monitoring",
    "reports": "/api/reports",
    "changes": "/api/changes",
    "accounts": "/api/accounts",
    "project_files": "/api/files?scope=documents",
    "aerial_files": "/api/files?scope=aerial",
    "simulation_files": "/api/files?scope=simulation",
    "report_files": "/api/files?scope=reports",
    "archived_files": "/api/files?scope=documents&archived=1",
}

SCOPES = ["documents", "aerial", "simulation", "reports", "tool", "system"]


def request(method, path, body=None, cookie=None, timeout=60):
    conn = http.client.HTTPSConnection(HOST, 443, timeout=timeout, context=CTX)
    headers = {"X-Dayun-Client": "platform", "Origin": ORIGIN, "Referer": ORIGIN + "/"}
    if cookie:
        headers["Cookie"] = cookie
    if body is not None:
        headers["Content-Type"] = "application/json"
    full = path
    if "sharecode=" not in full:
        full += ("&" if "?" in full else "?") + SHARE.lstrip("?")
    conn.request(method, full, body=json.dumps(body) if body is not None else None, headers=headers)
    response = conn.getresponse()
    data = response.read()
    result = (response.status, data, response.getheader("Set-Cookie"))
    conn.close()
    return result


def parse_cookies(raw):
    if not raw:
        return ""
    return "; ".join(p.strip().split(";")[0].strip() for p in raw.split(",") if "=" in p)


def main():
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = os.path.join(ROOT, "backups", "live-backup-" + stamp)
    os.makedirs(out_dir, exist_ok=True)
    files_dir = os.path.join(out_dir, "file-bodies")
    os.makedirs(files_dir, exist_ok=True)

    status, body, set_cookie = request("POST", "/api/login",
                                      {"username": USER, "password": PASSWORD})
    if status != 200:
        print("Login failed: HTTP", status, body.decode(errors="replace")[:200])
        return 1
    cookie = parse_cookies(set_cookie)
    print("Logged in; starting export\n")

    manifest = {"backupTime": datetime.now().isoformat(timespec="seconds"),
                "source": ORIGIN, "account": USER, "endpoints": {}}
    file_entries = []

    for name, path in ENDPOINTS.items():
        try:
            s, b, _ = request("GET", path, cookie=cookie)
            ok = s == 200
            manifest["endpoints"][name] = {"path": path, "status": s, "bytes": len(b)}
            if ok:
                with open(os.path.join(out_dir, name + ".json"), "wb") as f:
                    f.write(b)
                try:
                    parsed = json.loads(b)
                    for key in ("files", "reports", "items", "results"):
                        if isinstance(parsed, dict) and isinstance(parsed.get(key), list):
                            file_entries.extend(x for x in parsed[key] if isinstance(x, dict) and x.get("id"))
                except Exception:
                    pass
            print(("  OK  " if ok else "  --  ") + f"{name:20s} HTTP {s:3d}  {len(b):8d} bytes")
        except Exception as exc:
            manifest["endpoints"][name] = {"path": path, "error": str(exc)}
            print(f"  !!  {name}: {exc}")

    # Also enumerate every scope, since uploads may exist outside documents.
    for scope in SCOPES:
        try:
            s, b, _ = request("GET", "/api/files?scope=" + scope, cookie=cookie)
            if s == 200:
                rows = json.loads(b).get("files", [])
                file_entries.extend(rows)
        except Exception:
            pass

    seen = set()
    downloaded = 0
    for entry in file_entries:
        fid = entry.get("id")
        if not fid or fid in seen:
            continue
        seen.add(fid)
        name = str(entry.get("name") or fid).replace("/", "_").replace("\\", "_")
        try:
            s, b, _ = request("GET", "/api/files/" + fid, cookie=cookie)
            if s == 200 and b:
                with open(os.path.join(files_dir, fid[:8] + "_" + name), "wb") as f:
                    f.write(b)
                downloaded += 1
        except Exception:
            pass

    manifest["fileCount"] = len(seen)
    manifest["bodiesDownloaded"] = downloaded
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"\nFile index: {len(seen)} items, bodies downloaded: {downloaded}")
    print("Backup directory: " + out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
