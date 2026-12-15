"""Offline tests. Use temporary files, a disposable SQLite database and no network."""

import hashlib
import json
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
SCRIPT = SCRIPTS / "stage-site.py"
sys.path.insert(0, str(SCRIPTS))
import site_files

stage = runpy.run_path(str(SCRIPT))
prepare, check = stage["prepare"], stage["check"]


def put(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(data)


class SiteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / "site"
        self.web = self.site / "public-web"
        self.output = self.root / "ready"
        self.store = self.root / "backups"
        self.data = self.root / "export"
        self.image = self.data / "gallery/café.png"
        self.manifest = self.root / "inventory.json"
        self.state = self.store / ".last-sync.json"
        put(self.site / "dist-server/server.mjs", b"// compiled server")
        put(self.web / "index.html", b'<img src="images/photo.jpg">')
        put(self.web / "images/photo.jpg", b"abc")
        put(self.image, b"one")
        self.write_manifest()

    def write_manifest(self):
        data = {"complete": True, "files": {p.relative_to(self.data).as_posix():
                hashlib.sha256(p.read_bytes()).hexdigest() for p in self.data.rglob("*") if p.is_file()}}
        self.manifest.write_text(json.dumps(data), encoding="utf8")

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True,
                                encoding="utf8", errors="replace", timeout=20)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertNotIn("private-value", result.stdout + result.stderr)
        if ok:
            return json.loads(result.stdout)
        self.assertFalse(result.stdout)

    def run_export(self, ok=True):
        return self.cli("node", self.site, self.output, "--data", self.data, "--backups", self.store,
                        "--manifest", self.manifest, ok=ok)

    def offline(self):
        return prepare("node", self.site, self.output, data=self.data, backups=self.store, offline=True)

    def assert_blocked(self):
        self.assertFalse(self.output.exists())
        state = json.loads(self.state.read_text())
        self.assertIs(state["needsPublish"], False)
        self.assertIs(state["syncComplete"], False)

    def test_static_preserves_assets_without_extra_layer(self):
        result = self.cli("static", self.web, self.output)
        self.assertEqual(result["kind"], "static")
        self.assertEqual(site_files.inventory(self.web), site_files.inventory(self.output))
        self.assertTrue((self.output / "index.html").exists())

    def test_website_zip_has_only_selected_web_files_at_root(self):
        approved = self.root / "approved.json"
        put(approved, b'{"files":["index.html","images/photo.jpg"]}')
        archive = self.root / "website.zip"
        result = self.cli("static", self.web, self.output, "--zip", archive, "--public-list", approved)
        self.assertTrue(result["zipCreated"])
        with zipfile.ZipFile(archive) as site:
            self.assertEqual(sorted(site.namelist()), ["images/photo.jpg", "index.html"])
            self.assertIsNone(site.testzip())
            for name in site.namelist():
                self.assertEqual(site.read(name), (self.web / name).read_bytes())

    def test_website_zip_cannot_overwrite_or_include_itself(self):
        keep = self.root / "existing.zip"
        put(keep, b"old")
        for bad in (keep, self.web / "archive.zip", self.output / "site.zip", self.root / "web.bin"):
            self.cli("static", self.web, self.output, "--zip", bad, ok=False)
            self.assertFalse(self.output.exists())
        self.assertEqual(keep.read_bytes(), b"old")

    def test_website_zip_respects_privacy_checks(self):
        archive = self.root / "website.zip"
        put(self.web / "backups/private.txt", b"private-value")
        self.cli("static", self.web, self.output, "--zip", archive, ok=False)
        self.assertFalse(archive.exists())
        self.assertFalse(self.output.exists())

    def test_failed_website_zip_leaves_no_partial_outputs(self):
        archive = self.root / "website.zip"
        with patch.object(zipfile.ZipFile, "write", side_effect=OSError("simulated disk failure")):
            with self.assertRaises(OSError):
                prepare("static", self.web, self.output, archive=archive)
        self.assertFalse(archive.exists())
        self.assertFalse(self.output.exists())

    def test_local_only_urls_and_missing_static_assets(self):
        for url in ("file:///C:/photos/a.jpg", "http://localhost:8000/img", "C:/secret.jpg",
                    "http://127.0.0.1:3000/a", "blob:https://demo.test/temp", "images/Photo.jpg"):
            put(self.web / "index.html", f'<img src="{url}">'.encode())
            with self.assertRaises(site_files.Stop):
                prepare("static", self.web, self.output)
            self.assertFalse(self.output.exists())

    def test_encoded_static_paths_and_nonlocal_assets(self):
        put(self.web / "images/a b.png", b"image")
        put(self.web / "pages/about.html",
            b'<img src="../images/a%20b.png?v=3"><img src="https://example.org/remote.jpg">'
            b'<a download href="/images/photo.jpg">download</a>')
        result = prepare("static", self.web, self.output)
        self.assertEqual(result["rootRelativeUrls"], 1)
        self.assertEqual((self.output / "images/a b.png").read_bytes(), b"image")

    def test_regular_links_to_missing_files_stop_staging(self):
        put(self.web / "index.html", b'<a href="files/flyer.txt">Flyer</a>')
        self.cli("static", self.web, self.output, ok=False)
        self.assertFalse(self.output.exists())
        put(self.web / "files/flyer.txt", b"Reading club")
        result = self.cli("static", self.web, self.output)
        self.assertEqual(result["rootRelativeUrls"], 0)

    def test_node_allowlist_skips_workspace_files(self):
        for name in (".env", "scripts/publish.config", "backups/private.json", "seed-data/old.db",
                     "data-runtime/data.db", "dist-server/debug.map", ".git/config"):
            put(self.site / name, b"private-value")
        put(self.site / "env.config", b"# private-value\nPUBLIC_ORIGIN=https://demo.example.org\n"
                                      b"SQLITE_JOURNAL_MODE=DELETE\n")
        result = self.cli("node", self.site, self.output)
        self.assertFalse(result["includesData"])
        names = site_files.inventory(self.output, bundle=True)
        self.assertEqual(set(names), {"dist-server/server.mjs", "public-web/index.html",
                                     "public-web/images/photo.jpg", "env.config"})
        self.assertNotIn("private-value", (self.output / "env.config").read_text())

    def test_private_config_rejected(self):
        for value in (b"PASSWORD=private-value", b"PUBLIC_ORIGIN=https://demo.test?token=private-value",
                      b"SQLITE_JOURNAL_MODE=private-value", b"PUBLIC_ORIGIN=https://u:private-value@demo.test"):
            put(self.site / "env.config", value)
            self.cli("node", self.site, self.output, ok=False)
            self.assertFalse(self.output.exists())

    def test_nested_private_files_rejected(self):
        for name in (".env", ".env.local", "publish.config", "access.key", "env.config",
                     "backups/log", "credentials.json"):
            path = self.web / "assets" / name
            put(path, b"private-value")
            with self.assertRaises(site_files.Stop):
                prepare("static", self.web, self.output)
            self.assertFalse(self.output.exists())
            path.unlink()

    def test_does_not_overwrite_or_nest(self):
        put(self.output / "existing", b"keep")
        self.cli("static", self.web, self.output, ok=False)
        self.assertEqual((self.output / "existing").read_bytes(), b"keep")
        self.cli("node", self.site, self.site / "build", ok=False)
        self.output = self.data / "build"
        self.run_export(ok=False)

    def test_missing_entry(self):
        (self.web / "index.html").unlink()
        self.cli("node", self.site, self.output, ok=False)
        self.cli("static", self.web, self.output, ok=False)

    def test_entry_case_matters_even_on_windows(self):
        (self.web / "index.html").rename(self.web / "intermediate.html")
        (self.web / "intermediate.html").rename(self.web / "INDEX.HTML")
        for kind, source in [("static", self.web), ("node", self.site)]:
            self.cli(kind, source, self.output, ok=False)
            self.assertFalse(self.output.exists())

    def test_only_selected_images(self):
        approved = self.root / "approved.json"
        put(approved, b'{"files":["index.html","images/photo.jpg"]}')
        extra = self.web / "images/private.jpg"
        put(extra, b"unselected")
        for kind, source in [("static", self.web), ("node", self.site)]:
            self.cli(kind, source, self.output, "--public-list", approved, ok=False)
            self.assertFalse(self.output.exists())
        extra.unlink()
        self.cli("static", self.web, self.output, "--public-list", approved)
        self.assertFalse((self.output / "images/private.jpg").exists())

    def test_requires_a_source_of_truth_for_data(self):
        self.cli("node", self.site, self.output, "--data", self.data, "--backups", self.store, ok=False)
        self.cli("node", self.site, self.output, "--offline", ok=False)
        self.assertFalse(self.output.exists())

    def test_complete_round_trip(self):
        result = self.run_export()
        run = result["runId"]
        self.assertTrue(all(result[k] is True for k in
                            ("listComplete", "backupComplete", "syncComplete", "needsPublish")))
        self.assertEqual(self.cli("verify", self.output, self.store, run), result)
        self.assertEqual(site_files.inventory(self.data), site_files.inventory(self.store / run / "data"))
        self.assertEqual(site_files.inventory(self.data), site_files.inventory(self.output / "seed-data"))
        self.assertFalse((self.output / "backups").exists())
        self.assertTrue(self.cli("confirm", self.output, self.store, run)["confirmed"])
        self.cli("confirm", self.output, self.store, run, ok=False)
        self.output = self.root / "again"
        self.assertFalse(self.run_export()["needsPublish"])

    def test_same_name_same_size_different_content_keeps_old_snapshot(self):
        first = self.offline()
        check(self.output, self.store, first["runId"], confirm=True)
        self.output = self.root / "updated"
        put(self.image, b"two")
        changed = self.offline()
        self.assertTrue(changed["needsPublish"])
        self.assertEqual((self.output / "seed-data/gallery/café.png").read_bytes(), b"two")
        old = self.store / first["runId"] / "data/gallery/café.png"
        self.assertEqual(old.read_bytes(), b"one")

    def test_unconfirmed_run_is_still_pending_and_stale_id_is_blocked(self):
        first = self.offline()
        original = self.output
        self.output = self.root / "again"
        self.assertTrue(self.offline()["needsPublish"])
        self.cli("confirm", original, self.store, first["runId"], ok=False)

    def test_code_only_change_detected(self):
        first = self.offline()
        check(self.output, self.store, first["runId"], confirm=True)
        put(self.web / "index.html", b"new version")
        self.output = self.root / "updated"
        self.assertTrue(self.offline()["needsPublish"])

    def test_incomplete_malformed_or_mismatched_export(self):
        for raw in (b"{", b'{"complete":false}', b'{"complete":true,"files":{}}',
                    b'{"complete":true,"complete":false}', b'{"complete":true,"files":null}'):
            put(self.manifest, raw)
            self.run_export(ok=False)
            self.assert_blocked()
        self.write_manifest()
        put(self.image, b"two")
        self.run_export(ok=False)
        self.assert_blocked()

    def test_failed_run_preserves_previous_verified_copy(self):
        first = self.run_export()
        original = self.output
        backup = self.store / first["runId"]
        before = site_files.inventory(backup)
        self.output = self.root / "again"
        self.image.unlink()
        self.run_export(ok=False)
        self.assert_blocked()
        self.assertEqual(site_files.inventory(backup), before)
        self.cli("verify", original, self.store, first["runId"], ok=False)

    def test_majority_removal_blocked(self):
        for name in ("two", "three"):
            put(self.data / name, b"data")
        first = self.offline()
        check(self.output, self.store, first["runId"], confirm=True)
        self.output = self.root / "again"
        for name in ("two", "three"):
            (self.data / name).unlink()
        with self.assertRaises(site_files.Stop):
            self.offline()
        self.assert_blocked()

    def test_partial_copy_or_concurrent_change_blocks_sync(self):
        copier = site_files.shutil.copyfile

        def changed(src, dest):
            copier(src, dest)
            if src == self.image:
                put(self.image, b"two")

        with patch.object(site_files.shutil, "copyfile", changed), self.assertRaises(site_files.Stop):
            self.offline()
        self.assert_blocked()

    def test_failed_sync_does_not_promote_partial_package(self):
        copier = site_files.shutil.copyfile

        def disk_error(src, dest):
            if "seed-data" in dest.parts:
                raise OSError("simulated disk failure")
            return copier(src, dest)

        with patch.object(site_files.shutil, "copyfile", disk_error), self.assertRaises(OSError):
            self.offline()
        self.assert_blocked()

    def test_cannot_verify_modified_package_or_backup(self):
        run = self.offline()["runId"]
        site_file = self.output / "public-web/index.html"
        old = site_file.read_bytes()
        put(site_file, b"modified")
        self.cli("verify", self.output, self.store, run, ok=False)
        put(site_file, old)
        put(self.store / run / "data/gallery/café.png", b"bad")
        self.cli("confirm", self.output, self.store, run, ok=False)
        self.assertFalse((self.store / ".last-published.json").exists())

    def test_no_schema_dependency(self):
        path = self.data / "whatever.sqlite"
        conn = sqlite3.connect(path)
        try:
            conn.execute("CREATE TABLE gallery (caption TEXT)")
            conn.execute("INSERT INTO gallery VALUES ('demo')")
            conn.commit()
        finally:
            conn.close()
        self.offline()
        restored = sqlite3.connect(self.output / "seed-data/whatever.sqlite")
        try:
            self.assertEqual(restored.execute("SELECT * FROM gallery").fetchall(), [("demo",)])
        finally:
            restored.close()

    def test_unclean_database_or_private_seed_blocked(self):
        for name in ("demo.db-wal", "demo.db-journal", "private.pem", ".env"):
            put(self.data / name, b"private-value")
            with self.assertRaises(site_files.Stop):
                self.offline()
            self.assert_blocked()
            (self.data / name).unlink()

    def test_lock_prevents_competing_job(self):
        (self.store / ".anchor-lock").mkdir(parents=True)
        self.run_export(ok=False)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
