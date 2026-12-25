"""Offline checks for the standard skill ZIP across project directories."""

import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
ROOT = SKILL.parent
BUILDER = runpy.run_path(str(SKILL / "maintenance/build_package.py"))
STANDARD = SKILL / "downloads/anchor.zip"


class PackageTests(unittest.TestCase):
    def test_single_archive_matches_public_sources(self):
        BUILDER["check"]()
        self.assertEqual(list(STANDARD.parent.glob("*.zip")), [STANDARD])
        with zipfile.ZipFile(STANDARD) as standard:
            paths = standard.namelist()
            self.assertIn("anchor/LICENSE", paths)
            self.assertIn("anchor/docs/anchor-sample.gif", paths)
            for name in paths:
                self.assertEqual(Path(name).parts[0], "anchor")
                self.assertFalse(set(Path(name).parts) & {
                    ".env", "publish.config", "backups", "__pycache__", "maintenance", "downloads", ".."})
                self.assertFalse(name.endswith(".zip"))
                if not name.endswith(".gif"):
                    self.assertNotRegex(standard.read(name).decode(), r"[\u3400-\u9fff]")

    def test_installed_readme_links_resolve_inside_archive(self):
        with zipfile.ZipFile(STANDARD) as archive:
            readme = archive.read("anchor/README.md").decode("utf8")
            paths = set(archive.namelist())
            for link in re.findall(r"\]\(([^)]+)\)|src=\"([^\"]+)\"", readme):
                link = next(part for part in link if part)
                if link.startswith(("https://", "#")):
                    continue
                self.assertIn("anchor/" + link.split("#", 1)[0], paths,
                              f"Missing installed README resource: {link}")

    def test_standard_header_and_discovery_tags(self):
        source = (SKILL / "SKILL.md").read_text(encoding="utf8")
        with zipfile.ZipFile(STANDARD) as archive:
            self.assertEqual(archive.read("anchor/SKILL.md").decode(), source)
        header, _ = source.split("\n---\n", 1)
        self.assertIn("name: anchor\n", header)
        self.assertNotIn("allowed-tools", header)
        tags = json.loads(next(line.split(": ", 1)[1] for line in header.splitlines()
                               if line.startswith("  tags: ")))
        self.assertTrue({"codex", "claude-code", "gemini-cli", "github-copilot", "opencode", "cursor"}
                        .issubset(tags.split(", ")))

    def test_installed_helper_from_another_working_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            source = project / "public"
            source.mkdir()
            (source / "index.html").write_text("<html>Test</html>", encoding="utf8")
            for prefix in (".agents", ".claude", ".gemini", ".github", ".opencode", ".cursor"):
                with self.subTest(path=prefix), zipfile.ZipFile(STANDARD) as archive:
                    skills = project / prefix / "skills"
                    archive.extractall(skills)
                    installed = skills / "anchor"
                    self.assertTrue((installed / "SKILL.md").is_file())
                    target = project / ("published" + prefix)
                    result = subprocess.run(
                        [sys.executable, str(installed / "scripts/stage-site.py"),
                         "static", str(source), str(target)], cwd=project,
                        capture_output=True, timeout=20)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual((target / "index.html").read_text(), "<html>Test</html>")

    def test_markdown_links_have_exact_paths(self):
        paths = {p.relative_to(ROOT).as_posix() for p in SKILL.rglob("*")}
        paths.update(p.relative_to(ROOT).as_posix() for p in (ROOT / "timestop").rglob("*"))
        paths.update({"LICENSE", "README.md", "README.zh-CN.md", "anchor", "timestop"})
        for name in sorted(p for p in paths if p.endswith(".md") and
                           (p.startswith("anchor/") or p in {"README.md", "README.zh-CN.md"})):
            content = (ROOT / name).read_text(encoding="utf8")
            for link in re.findall(r"\]\(([^)]+)\)", content):
                if "/raw/refs/heads/main/" in link:
                    self.assertIn(link.split("/raw/refs/heads/main/")[1], paths)
                elif not link.startswith(("https://", "#")):
                    parts = list(Path(name).parent.parts)
                    for part in link.split("#")[0].split("/"):
                        if part == "..":
                            parts.pop()
                        elif part not in ("", "."):
                            parts.append(part)
                    self.assertIn("/".join(parts), paths, f"{name} links to {link}")


if __name__ == "__main__":
    unittest.main()
