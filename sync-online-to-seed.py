#!/usr/bin/env python3
"""
Consolidate live file state into the publish package's seed-data/ snapshot.

Usage:
    python sync-online-to-seed.py            # sync only, do not publish
    python sync-online-to-seed.py --dry-run  # preview changes without writing

Principle:
    A sandbox rebuild restores data from the seed-data/ snapshot shipped in the
    publish package. Merge new file bodies and database rows into seed-data/,
    then republish once — those files become initial files and survive any rebuild.

Notes:
    - This tool only edits local files; it never writes to the live site.
    - To take effect online, republish after syncing.
    - Only file-type data is synced; structured data (reports, settings) is not.

Environment variables: BACKUP_HOST / BACKUP_SHARE / BACKUP_USER / BACKUP_PASSWORD /
BACKUP_WORKSPACE / SEED_DIR. Or configure them centrally in scripts/publish.config.
"""
import http.client
import json
import os
import shutil
import sqlite3
import ssl
import sys
from datetime import datetime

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
ROOT = os.environ.get("BACKUP_WORKSPACE") or _CONFIG.get("WORKSPACE") or os.getcwd()
SEED = os.environ.get("SEED_DIR") or os.path.join(ROOT, _CONFIG.get("PROJECT_DIR", ""), "seed-data")
OBJECTS = os.path.join(SEED, "objects")
DB_FILE = os.path.join(SEED, "db", "platform.db")
CTX = ssl.create_default_context()
ORIGIN = "https://" + HOST
if not HOST:
    raise SystemExit("Missing HOST: set BACKUP_HOST or write HOST=<domain> in publish.config")
SCOPES = ["documents", "aerial", "simulation", "reports", "tool", "system"]
# Known test leftovers; never consolidate into the initial snapshot
TEST_NAMES = ("smoke.txt", "test-share-")


def request(method, path, body=None, cookie=None, timeout=90):
    conn = http.client.HTTPSConnection(HOST, 443, timeout=timeout, context=CTX)
    h = {"X-Dayun-Client": "platform", "Origin": ORIGIN, "Referer": ORIGIN + "/"}
    if cookie:
        h["Cookie"] = cookie
    if body is not None:
        h["Content-Type"] = "application/json"
    full = path if "sharecode=" in path else path + (("&" if "?" in path else "?") + SHARE.lstrip("?"))
    conn.request(method, full, body=json.dumps(body) if body is not None else None, headers=h)
    r = conn.getresponse()
    data = r.read()
    out = (r.status, data, r.getheader("Set-Cookie"))
    conn.close()
    return out


def parse_cookies(raw):
    return "; ".join(p.strip().split(";")[0].strip() for p in (raw or "").split(",") if "=" in p)


def object_key_for(row):
    # Matches the server upload(): system assets live in assets/, uploads in uploads/<id>/
    if row.get("scope") == "system":
        return "assets/" + str(row.get("name") or "")
    return "uploads/" + str(row.get("id")) + "/" + str(row.get("name") or "")


def main(dry_run=False):
    if not os.path.exists(DB_FILE):
        print("seed-data/db/platform.db not found")
        return 1

    s, b, sc = request("POST", "/api/login", {"username": USER, "password": PASSWORD})
    if s != 200:
        print("Login failed: HTTP", s, b.decode(errors="replace")[:150])
        return 1
    cookie = parse_cookies(sc)
    print("Logged in to the live platform\n")

    rows = {}
    fetch_complete = True
    for scope in SCOPES:
        for archived in (0, 1):
            try:
                s, b, _ = request("GET", f"/api/files?scope={scope}&archived={archived}", cookie=cookie)
                if s == 200:
                    for r in json.loads(b).get("files", []):
                        if r.get("id"):
                            rows[r["id"]] = r
                else:
                    # Any failed list must not be treated as "deleted online".
                    fetch_complete = False
                    print(f"  !! list {scope}(archived={archived}) returned HTTP {s}; skipping deletions")
            except Exception as exc:
                fetch_complete = False
                print(f"  !! list {scope}(archived={archived}) failed: {exc}; skipping deletions")
    print(f"Live file records: {len(rows)}, list complete: {'yes' if fetch_complete else 'no'}\n")

    # Back up seed-data before modifying so the change can be rolled back.
    if not dry_run:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_root = os.path.join(ROOT, "backups", "seed-before-change-" + stamp)
        os.makedirs(os.path.dirname(backup_root), exist_ok=True)
        shutil.copytree(SEED, backup_root)
        print("Backed up pre-change seed-data ->", backup_root, "\n")

    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cols = [r[1] for r in cur.execute("PRAGMA table_info(files)").fetchall()]
    has_archived = "archived" in cols
    existing = {r[0]: r[1] for r in cur.execute("SELECT id, object_key FROM files").fetchall()}
    existing_archived = (
        {r[0]: r[1] for r in cur.execute("SELECT id, archived FROM files").fetchall()}
        if has_archived else {}
    )

    added_records = 0
    added_files = 0
    archived_updates = 0
    skipped = 0
    kept_ids = set()

    for fid, row in rows.items():
        name = str(row.get("name") or "")
        if any(t in name for t in TEST_NAMES):
            skipped += 1
            continue
        kept_ids.add(fid)
        key = existing.get(fid) or object_key_for(row)
        target = os.path.join(OBJECTS, key.replace("/", os.sep))

        if not os.path.exists(target):
            if not dry_run:
                s, data, _ = request("GET", "/api/files/" + fid, cookie=cookie)
                if s == 200 and data:
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target, "wb") as f:
                        f.write(data)
                    mime = str(row.get("mime") or "application/octet-stream")
                    with open(target + ".__content_type", "w", encoding="utf-8") as f:
                        f.write(mime)
                    added_files += 1
                else:
                    print(f"  !! body download failed, skipping: {name} (HTTP {s})")
                    # A failed download must not be treated as a deletion; keep the id.
                    continue
            else:
                added_files += 1

        if fid not in existing:
            if not dry_run:
                cur.execute(
                    "INSERT OR IGNORE INTO files"
                    "(id,scope,category,title,name,object_key,mime,size,date,note,created_by,created_at,archived,revision)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (fid, row.get("scope"), row.get("category") or "uncategorized",
                     row.get("title") or name, name, key, row.get("mime"),
                     row.get("size") or 0, row.get("date") or "",
                     row.get("note") or "", row.get("createdBy") or USER,
                     row.get("createdAt") or "", row.get("archived") or 0,
                     row.get("revision") or 1),
                )
            added_records += 1
        elif has_archived:
            # Sync archive state, otherwise files resurrect or vanish after republish.
            want = int(row.get("archived") or 0)
            if int(existing_archived.get(fid) or 0) != want:
                if not dry_run:
                    cur.execute("UPDATE files SET archived=? WHERE id=?", (want, fid))
                archived_updates += 1

    # Remove orphan rows with no body (old test leftovers) so no broken entries appear after rebuild.
    orphan_ids = []
    for fid, key in cur.execute("SELECT id, object_key FROM files").fetchall():
        p = os.path.join(OBJECTS, (key or "").replace("/", os.sep))
        if not os.path.exists(p):
            orphan_ids.append(fid)

    # Files deleted online must also be removed from the snapshot, or they resurrect on republish.
    # Safety valves: skip deletion if the list is incomplete, empty, or too many deletions.
    removed_ids = []
    delete_allowed = fetch_complete and len(kept_ids) > 0
    candidates = [fid for fid in existing if fid not in kept_ids]
    if delete_allowed and len(candidates) > max(3, len(existing) // 2):
        delete_allowed = False
        print(f"  !! {len(candidates)} pending deletions exceed the safety threshold; skipping (possible API failure)")
    if not fetch_complete:
        print("  !! live list incomplete; skipping deletions")
    if delete_allowed:
        removed_ids = candidates
        for fid in removed_ids:
            key = existing.get(fid) or ""
            p = os.path.join(OBJECTS, key.replace("/", os.sep))
            if not dry_run:
                cur.execute("DELETE FROM files WHERE id=?", (fid,))
                for f in (p, p + ".__content_type"):
                    try:
                        if f and os.path.exists(f):
                            os.remove(f)
                    except OSError:
                        pass

    if not dry_run:
        if orphan_ids:
            cur.executemany("DELETE FROM files WHERE id=?", [(i,) for i in orphan_ids])
        conn.commit()
    conn.close()

    changed = (added_files + added_records + archived_updates + len(removed_ids) + len(orphan_ids)) > 0
    print("=" * 60)
    print("  Consolidation result" + (" (dry run, no changes written)" if dry_run else ""))
    print("=" * 60)
    print(f"  New file bodies written:   {added_files}")
    print(f"  New database rows written: {added_records}")
    print(f"  Archive state updates:     {archived_updates}")
    print(f"  Online deletions mirrored: {len(removed_ids)}")
    print(f"  Test leftovers skipped:    {skipped}")
    print(f"  Orphan rows cleaned:       {len(orphan_ids)}")
    print(f"  Changes detected:          {'yes' if changed else 'no'}")

    # Machine-readable state for the scheduled automation.
    if not dry_run:
        state = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "newFiles": added_files,
            "newRows": added_records,
            "archiveUpdates": archived_updates,
            "removed": len(removed_ids),
            "listComplete": fetch_complete,
            "changed": changed,
            "needsPublish": changed,
        }
        state_file = os.path.join(ROOT, "backups", ".last-sync.json")
        os.makedirs(os.path.dirname(state_file), exist_ok=True)
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        if changed:
            print("\n  Next: republish once so this snapshot becomes the live initial state.")
            print("  Until then, the live site is unaffected.")
        else:
            print("\n  No changes; skip publishing to avoid an unnecessary restart.")
    return 0


if __name__ == "__main__":
    sys.exit(main(dry_run="--dry-run" in sys.argv))
