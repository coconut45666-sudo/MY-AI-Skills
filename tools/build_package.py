"""Build the WorkBuddy distribution from a fixed list of public files."""

import argparse
import io
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "anchor"
PACKAGE = ROOT / "packages" / "anchor-workbuddy.zip"
RESOURCES = (
    "GUIDE.md",
    "README.md",
    "references/automation.md",
    "references/data-durability.md",
    "references/publish-adaptations.md",
    "scripts/site_files.py",
    "scripts/stage-site.py",
)


def contents():
    meta = json.loads((SKILL / "_meta.json").read_text(encoding="utf8"))
    source = (SKILL / "SKILL.md").read_text(encoding="utf8")
    header, body = source.split("\n---\n", 1)
    description = next(line for line in header.splitlines() if line.startswith("description: "))
    fields = ("name", "display_name", "display_name_en", "description_zh", "description_en",
              "version", "author", "license")
    values = [f"{key}: {json.dumps(meta[key], ensure_ascii=False)}" for key in fields]
    workbuddy = "\n".join(["---", *values, description, "---", body])
    yield "anchor/SKILL.md", workbuddy.encode()
    yield "anchor/LICENSE", (ROOT / "LICENSE").read_text(encoding="utf8").encode()
    for relative in RESOURCES:
        yield "anchor/" + relative, (SKILL / relative).read_text(encoding="utf8").encode()


def build():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as output:
        for name, data in contents():
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def check():
    expected = dict(contents())
    with zipfile.ZipFile(PACKAGE) as archive:
        if archive.namelist() != list(expected) or archive.testzip() is not None:
            raise ValueError("Invalid package file list or CRC")
        for name, data in expected.items():
            if archive.read(name) != data:
                raise ValueError(f"Outdated package member: {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the existing archive only")
    args = parser.parse_args()
    if not args.check:
        PACKAGE.parent.mkdir(exist_ok=True)
        PACKAGE.write_bytes(build())
    check()
    print(f"Verified {PACKAGE.name} against source.")
