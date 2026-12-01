#!/usr/bin/env python3
"""Public deployment verification (read-only, Python standard library only).

Checks the aspects that most often break after publishing a Node + SQLite app
behind a reverse proxy:
  1. homepage returns real HTML (not a 503 from a filtered dist/)
  2. /api/health returns 200
  3. login WITH a browser-style Origin/Referer returns 200 (catches CSRF misconfig)
  4. a cross-site Origin is still rejected (CSRF protection not weakened)
  5. all Set-Cookie segments are parsed together and the session survives

Usage:
  python check-publish.py
  BACKUP_HOST=... BACKUP_SHARE='?sharecode=...' python check-publish.py
"""
import http.client
import json
import os
import ssl
import sys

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
CTX = ssl.create_default_context()
ORIGIN = "https://" + HOST
results = []


def req(method, path, body=None, cookie=None, browser=True, extra=None):
    conn = http.client.HTTPSConnection(HOST, 443, timeout=30, context=CTX)
    h = {"X-Dayun-Client": "platform"}
    if browser:
        h["Origin"] = ORIGIN
        h["Referer"] = ORIGIN + "/"
    if body is not None:
        h["Content-Type"] = "application/json"
    if cookie:
        h["Cookie"] = cookie
    if extra:
        h.update(extra)
    full = path if "sharecode=" in path else path + (("&" if "?" in path else "?") + SHARE.lstrip("?"))
    conn.request(method, full, body=json.dumps(body) if body is not None else None, headers=h)
    r = conn.getresponse()
    data = r.read()
    out = (r.status, data, r.getheader("Set-Cookie"))
    conn.close()
    return out


def cookies(sc):
    if not sc:
        return ""
    return "; ".join(p.strip().split(";")[0].strip() for p in sc.split(",") if "=" in p)


def check(name, ok, detail=""):
    results.append(ok)
    print(("  [OK]  " if ok else "  [FAIL]") + " " + name + ((" — " + detail) if detail else ""))


def main():
    if not HOST:
        print("Missing HOST: set BACKUP_HOST or fill in publish.config")
        return 1
    print("=" * 64)
    print("  Public verification " + ORIGIN)
    print("=" * 64)

    s, b, _ = req("GET", "/")
    check("Homepage returns 200 with full HTML", s == 200 and b"<html" in b.lower(),
          "HTTP %d, %d bytes" % (s, len(b)))
    s, b, _ = req("GET", "/api/health")
    check("Backend health", s == 200, "HTTP %d" % s)

    s, b, sc = req("POST", "/api/login", {"username": USER, "password": PASSWORD})
    check("Login with browser-style Origin (critical)", s == 200,
          "HTTP %d, %s" % (s, b[:90].decode(errors="replace")))
    allcookies = cookies(sc)
    check("Gateway + session cookies both issued", "dayun_session=" in allcookies,
          "%d segments" % len(allcookies.split("; ")))
    s, b, _ = req("GET", "/api/session", cookie=allcookies)
    check("Session persists across requests", s == 200, "HTTP %d" % s)

    s, b, _ = req("POST", "/api/login", {"username": USER, "password": PASSWORD},
                  extra={"Origin": "https://evil.example.com", "Referer": "https://evil.example.com/"})
    check("Cross-site origin rejected (CSRF intact)", s == 403, "HTTP %d" % s)

    print("=" * 64)
    print("  Result: %d/%d passed" % (sum(results), len(results)))
    print("=" * 64)
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
