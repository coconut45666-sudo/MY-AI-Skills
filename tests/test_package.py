"""Distribution checks for the standard skill and the WorkBuddy upload."""

import json
import re
import runpy
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
builder = runpy.run_path(str(ROOT / "tools/build_package.py"))


class PackageTests(unittest.TestCase):
    def test_zip_matches_sources(self):
        builder["check"]()
        with zipfile.ZipFile(builder["PACKAGE"]) as package:
            files = package.namelist()
            self.assertIn("anchor/LICENSE", files)
            self.assertTrue(all(f.startswith("anchor/") for f in files))
            self.assertFalse(any(set(Path(f).parts) & {".env", "publish.config", "backups", "__pycache__"}
                                 for f in files))
            workbuddy = package.read("anchor/SKILL.md").decode()
        source = (ROOT / "anchor/SKILL.md").read_text(encoding="utf8")
        source_header, instructions = source.split("\n---\n", 1)
        meta = json.loads((ROOT / "anchor/_meta.json").read_text(encoding="utf8"))
        self.assertIn("name: anchor\n", source_header)
        self.assertIn(f'version: "{meta["version"]}"', source_header)
        self.assertRegex(source_header, r"(?m)^allowed-tools: [\w ]+$")
        header, body = workbuddy.split("\n---\n", 1)
        self.assertEqual(instructions, body)
        for key in ("name", "version", "author", "description_zh", "description_en", "display_name",
                    "display_name_en"):
            self.assertIn(f"{key}: {json.dumps(meta[key], ensure_ascii=False)}", header)

    def test_markdown_links_have_exact_paths(self):
        paths = {p.relative_to(ROOT).as_posix() for directory in ("anchor", "tools", "packages")
                 for p in (ROOT / directory).rglob("*")}
        paths.update({"LICENSE", "README.md", "anchor"})
        for path in sorted(name for name in paths if name.endswith(".md")):
            for link in re.findall(r"\]\(([^)]+)\)", (ROOT / path).read_text(encoding="utf8")):
                if not link.startswith(("https://", "#")):
                    parts = list(Path(path).parent.parts)
                    for part in link.split("#")[0].split("/"):
                        if part == "..":
                            parts.pop()
                        elif part not in ("", "."):
                            parts.append(part)
                    self.assertIn("/".join(parts), paths, f"{path} links to {link}")


if __name__ == "__main__":
    unittest.main()
