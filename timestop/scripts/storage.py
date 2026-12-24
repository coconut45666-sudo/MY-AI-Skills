"""One atomic local record per host and session. No network or provider code."""

import contextlib
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path


def base_dir():
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "TimeStop"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "TimeStop" / "Portable"
    return Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "timestop"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Store:
    def __init__(self, session, root=None, domain="host"):
        if not isinstance(session, str) or not session.strip() or len(session) > 512:
            raise ValueError("Session ID required")
        self.key = digest(domain + "\x00" + session)
        self.folder = Path(root) if root is not None else base_dir()
        self.path = self.folder / "timestop-v2.sqlite3"

    @contextlib.contextmanager
    def edit(self, create=True):
        if self.path.is_symlink() or self.folder.is_symlink():
            raise OSError("Unexpected state symlink")
        if not create and not self.path.exists():
            yield None
            return
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.path.exists():
            st = self.path.stat()
            if (
                not self.path.is_file()
                or st.st_nlink != 1
                or (hasattr(os, "getuid") and st.st_uid != os.getuid())
            ):
                raise OSError("Unexpected state file")
        else:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.close(fd)
            except FileExistsError:
                pass
        with contextlib.closing(
            sqlite3.connect(self.path, timeout=1.1, isolation_level=None)
        ) as con:
            con.execute("PRAGMA secure_delete=ON")
            con.execute("BEGIN IMMEDIATE")
            try:
                con.execute(
                    "CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, body TEXT NOT NULL)"
                )
                row = con.execute("SELECT body FROM sessions WHERE id=?", (self.key,)).fetchone()
                obj = json.loads(row[0]) if row else ({} if create else None)
                if row and (not isinstance(obj, dict) or obj.get("version") != 2):
                    raise ValueError("Invalid state")
                before = dict(obj) if obj is not None else None
                yield obj
                if obj is not None and obj != before:
                    if obj:
                        obj["version"] = 2
                        con.execute(
                            "INSERT OR REPLACE INTO sessions VALUES(?,?)",
                            (self.key, json.dumps(obj, ensure_ascii=False, separators=(",", ":"))),
                        )
                    else:
                        con.execute("DELETE FROM sessions WHERE id=?", (self.key,))
                con.commit()
            except BaseException:
                con.rollback()
                raise

    def read(self):
        with self.edit(False) as obj:
            return dict(obj) if obj is not None else None
