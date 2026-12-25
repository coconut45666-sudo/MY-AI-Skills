"""Build a single portable Agent Skills archive from reviewed resources."""

import argparse
import io
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
PACKAGE = SKILL / "downloads/anchor.zip"
RESOURCES = (
    "SKILL.md",
    "GUIDE.md",
    "README.md",
    "docs/anchor-actions.gif",
    "references/automation.md",
    "references/data-durability.md",
    "references/publish-adaptations.md",
    "references/publishing.md",
    "scripts/site_files.py",
    "scripts/stage-site.py",
)


def contents():
    for relative in RESOURCES:
        yield "anchor/" + relative, (SKILL / relative).read_bytes()
    yield "anchor/LICENSE", (SKILL.parent / "LICENSE").read_text(encoding="utf8").encode()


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
