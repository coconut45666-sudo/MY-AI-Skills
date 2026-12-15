"""File checks shared by the offline package and snapshot helpers."""

import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit


class Stop(Exception):
    """An operator-facing error without file contents or credentials."""


def require(condition, message):
    if not condition:
        raise Stop(message)


def atomic_json(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def read_json(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate key in JSON.")
        return result
    regular(path)
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(data, dict), "Expected a JSON object.")
    return data


def regular(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and not (getattr(info, "st_file_attributes", 0)
                                      & stat.FILE_ATTRIBUTE_REPARSE_POINT),
            "Expected regular files and directories. Links are unsupported.")


def separate(*paths):
    resolved = [p.resolve() for p in paths]
    for i, path in enumerate(resolved):
        for other in resolved[:i]:
            require(path != other and path not in other.parents and other not in path.parents,
                    "Use separate, non-nested input, output and backup directories.")


def check_name(name):
    folded = name.casefold()
    require(name == name.strip() and not name.endswith(".")
            and not re.search(r'[\x00-\x1f/\\:*?"<>|]', name)
            and not re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", folded),
            "Non-portable filename in input. Use a simple filename.")
    require(not folded.startswith(".") and folded not in {
        "publish.config", "backups", "env.config", "data-runtime", "node_modules",
        "seed-data", "secrets", "credentials.json", "id_rsa", "id_ed25519",
    } and not folded.endswith((".key", ".pem", ".p12", ".pfx", ".map", "-wal", "-shm", "-journal")),
        "Private or unsupported file in selected content. Review inputs before publishing.")


def files(root, *, bundle=False):
    regular(root, directory=True)
    names = set()
    for child in sorted(root.iterdir()):
        name = child.name.casefold()
        require(name not in names, "Filenames differ only in case.")
        names.add(name)
        if not (bundle and child.name in {"env.config", "seed-data"}):
            check_name(child.name)
        if child.is_dir():
            yield from files(child)
        else:
            regular(child)
            yield child


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inventory(root, *, bundle=False):
    return {p.relative_to(root).as_posix(): sha256(p) for p in files(root, bundle=bundle)}


class AssetCheck(HTMLParser):
    """Catch local-only URLs and missing literal assets without making requests."""

    def __init__(self, page, paths):
        super().__init__()
        self.base = "https://preview.invalid/" + quote(page)
        self.paths = paths
        self.root_relative = 0

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        for key in ("src", "href", "poster", "action"):
            raw = (attrs.get(key) or "").strip()
            if not raw or raw.startswith("#"):
                continue
            url = urlsplit(urljoin(self.base, raw))
            host = (url.hostname or "").rstrip(".")
            line = self.getpos()[0]
            require(url.scheme not in {"file", "blob"} and not re.match(r"^[a-zA-Z]:", raw)
                    and "\\" not in raw and host not in {"localhost", "::1", "0.0.0.0"}
                    and not host.endswith(".localhost") and not host.startswith("127."),
                    f"Local-only URL in HTML at line {line}. Include the asset in the site.")
            if tag == "base" and key == "href":
                self.base = url.geturl()
            if host == "preview.invalid" and raw.startswith("/") and not raw.startswith("//"):
                self.root_relative += 1
            path = unquote(url.path).lstrip("/")
            asset = (key in {"src", "poster"} and tag != "iframe"
                     or tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split()
                     or tag == "a" and key == "href" and ("download" in attrs or Path(path).suffix))
            if self.paths is not None and asset and host == "preview.invalid":
                require(path in self.paths,
                        f"Missing static asset in HTML at line {line}. Check the path and filename case.")


def check_pages(root, static, public_list):
    paths = inventory(root)
    require("index.html" in paths, "The homepage must be named exactly index.html.")
    if public_list is not None:
        approved = read_json(public_list).get("files")
        require(isinstance(approved, list) and all(isinstance(s, str) for s in approved)
                and sorted(approved) == sorted(paths),
                "Public files differ from the approved list. Review missing or extra files.")
    root_relative = 0
    for name in paths:
        if name.lower().endswith((".html", ".htm")):
            parser = AssetCheck(name, paths if static else None)
            parser.feed((root / name).read_text(encoding="utf-8-sig"))
            parser.close()
            root_relative += parser.root_relative
    return root_relative


def copy_verified(source, target, expected):
    target.mkdir(mode=0o700)
    for path in files(source):
        name = path.relative_to(source)
        require(name.as_posix() in expected, "File appeared during copy. Pause writes and retry.")
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    require(inventory(target) == expected and inventory(source) == expected,
            "Source changed or copy failed verification. Stop and review the export.")


def public_config(source):
    regular(source)
    config = {}
    for line in source.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        require(sep and key not in config and key in {"PUBLIC_ORIGIN", "SQLITE_JOURNAL_MODE"},
                "env.config permits PUBLIC_ORIGIN and SQLITE_JOURNAL_MODE only.")
        if key == "PUBLIC_ORIGIN":
            label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
            require(re.fullmatch(rf"https://{label}(?:\.{label})+", value),
                    "Use an exact HTTPS origin without a path, credentials or query.")
        else:
            require(value in {"DELETE", "WAL"}, "Expected DELETE or WAL.")
        config[key] = value
    return "".join(f"{key}={value}\n" for key, value in config.items())
