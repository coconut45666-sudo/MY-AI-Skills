"""Rebuild the two local ZIPs and their checksums. No network access or installation."""

import hashlib
import posixpath
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "downloads"
LANGS = ("en", "zh-CN")
PARTS = {
    "adapters": {".md", ".command", ".cmd"},
    "agents": {".yaml"},
    "scripts": {".py"},
    "references": {".md"},
    "tests": {".py", ".mjs"},
    "docs": {".md"},
}


def collect():
    """Only include public distribution files. Never recurse into local state or downloads."""
    paths = [
        ROOT / f"{name}{suffix}.md"
        for name in ("SKILL", "GUIDE", "README")
        for suffix in ("", ".zh-CN")
    ]
    for folder, exts in PARTS.items():
        for p in (ROOT / folder).rglob("*"):
            if p.suffix in exts and "__pycache__" not in p.parts and p.is_file():
                paths.append(p)
    files = {}
    for p in paths:
        if p.is_symlink() or not p.resolve().is_relative_to(ROOT):
            raise ValueError("Source outside the skill")
        files[p.relative_to(ROOT).as_posix()] = p.read_text(encoding="utf-8")
    files["LICENSE"] = (ROOT.parent / "LICENSE").read_text(encoding="utf-8")
    return files


def offline_readme(files, lang):
    name = "README.zh-CN.md" if lang == "zh-CN" else "README.md"
    nav = (
        "[使用说明](GUIDE.zh-CN.md) · [测试与限制](docs/TESTING.zh-CN.md)"
        if lang == "zh-CN"
        else "[User guide](GUIDE.md) · [Tests and limitations](docs/TESTING.md)"
    )
    body, n = re.subn(r"<!-- downloads -->.*?<!-- /downloads -->", nav, files[name], flags=re.S)
    if n != 1:
        raise ValueError("Missing download table")
    files[name] = body.replace("(../LICENSE)", "(LICENSE)")


def chinese_defaults(files):
    """Use Chinese entry points while preserving links to the English originals."""
    aliases = {"README.md": "README.en.md", "SKILL.md": "SKILL.en.md", "GUIDE.md": "GUIDE.en.md"}
    for path, text in list(files.items()):
        if not path.endswith(".md"):
            continue

        def link(m):
            url = m[1]
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), url))
            if target not in aliases:
                return m[0]
            return "](" + url[: -len(target)] + aliases[target]

        files[path] = re.sub(r"\]\(([^#)]+)(?=#|\))", link, text)
    for key, value in aliases.items():
        files[value] = files[key]
        files[key] = files[key[:-3] + ".zh-CN.md"]
    files["agents/openai.en.yaml"] = files["agents/openai.yaml"]
    files["agents/openai.yaml"] = files["agents/openai.zh-CN.yaml"]
    for command in ("control", "audit", "package_plugin", "install_codex"):
        path = f"scripts/{command}.py"
        files[path], n = re.subn(
            r'("--lang",[^\n]+?)default="en"', r'\1default="zh-CN"', files[path]
        )
        if n != 1:
            raise ValueError("Missing language default in " + path)


def build(lang):
    if lang not in LANGS:
        raise ValueError(lang)
    files = collect()
    for locale in LANGS:
        offline_readme(files, locale)
    if lang == "zh-CN":
        chinese_defaults(files)
    for path in ("adapters/codex/TimeStop.command", "adapters/codex/TimeStop.cmd"):
        text = files[path].replace("setup_codex.py", "setup_codex.py --lang " + lang)
        files[path] = text.replace("\n", "\r\n") if path.endswith(".cmd") else text
    OUT.mkdir(exist_ok=True)
    archive = OUT / f"timestop-{lang}.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for name, body in sorted(files.items()):
            info = zipfile.ZipInfo("timestop/" + name, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith(".command") else 0o100644) << 16
            z.writestr(
                info, body.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9
            )
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError("Broken ZIP")
    return archive


def main():
    sums = []
    for lang in LANGS:
        file = build(lang)
        sums.append(hashlib.sha256(file.read_bytes()).hexdigest() + "  " + file.name + "\n")
    (OUT / "SHA256SUMS.txt").write_bytes("".join(sums).encode("ascii"))
    print("".join(sums), end="")


if __name__ == "__main__":
    main()
