#!/usr/bin/env python3
"""Prepare a static site or single-port Node bundle locally. Never deploys."""

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
import uuid
import zipfile
from contextlib import contextmanager, nullcontext
from pathlib import Path

from site_files import (Stop, atomic_json, check_pages, copy_verified, inventory, public_config, read_json,
                        regular, require, separate, sha256)


@contextmanager
def exclusive(store):
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    regular(store, directory=True)
    lock = store / ".anchor-lock"
    require(not lock.exists(), "Another run or an interrupted job holds the snapshot lock.")
    lock.mkdir()
    try:
        yield
    finally:
        lock.rmdir()


def build(kind, source, bundle, public_list):
    regular(source, directory=True)
    if kind == "static":
        regular(source / "index.html")
        copy_verified(source, bundle, inventory(source))
        return check_pages(bundle, static=True, public_list=public_list)

    entry = Path("dist-server/server.mjs")
    web = Path("public-web")
    regular(source / entry.parent, directory=True)
    regular(source / entry)
    regular(source / web / "index.html")
    (bundle / entry.parent).mkdir(parents=True)
    shutil.copyfile(source / entry, bundle / entry)
    require(sha256(source / entry) == sha256(bundle / entry), "Server bundle copy failed.")
    copy_verified(source / web, bundle / web, inventory(source / web))
    root_relative = check_pages(bundle / web, static=False, public_list=public_list)

    config = source / "env.config"
    if config.exists() or config.is_symlink():
        (bundle / "env.config").write_text(public_config(config), encoding="utf8")
    return root_relative


def snapshot(data, store, run_id, manifest, previous):
    # A remote export must match an independent, complete source inventory.
    listing = inventory(data)
    require(listing, "Empty data directory. Review the source before replacing a snapshot.")
    if manifest is not None:
        expected = read_json(manifest)
        require(expected.get("complete") is True and listing == expected.get("files"),
                "Incomplete export or source inventory mismatch.")
    if previous:
        prior = previous["data"]
        require(len(prior.keys() - listing.keys()) * 2 <= len(prior),
                "More than half the last published paths are missing. Review manually.")

    final = store / run_id
    with tempfile.TemporaryDirectory(dir=store, prefix=".anchor-backup-") as temp:
        candidate = Path(temp) / "snapshot"
        candidate.mkdir(mode=0o700)
        copy_verified(data, candidate / "data", listing)
        atomic_json(candidate / "manifest.json", {"complete": True, "files": listing})
        candidate.rename(final)
        try:
            require(inventory(final / "data") == listing, "Saved backup failed verification.")
        except Exception:
            final.rename(candidate)
            raise
    return listing


def website_zip(folder, archive, expected):
    """Write the reviewed public files directly at the host's document root."""
    stream = archive.open("xb")
    try:
        with stream, zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as site:
            for path in expected:
                site.write(folder / path, arcname=path)
        with zipfile.ZipFile(archive) as site:
            require(site.namelist() == list(expected), "Website ZIP file list mismatch.")
            for path, digest in expected.items():
                with site.open(path) as member:
                    require(hashlib.file_digest(member, "sha256").hexdigest() == digest,
                            "Website ZIP content mismatch.")
    except BaseException:
        archive.unlink(missing_ok=True)
        raise


def prepare(kind, source, output, *, data=None, backups=None, manifest=None, offline=False,
            public_list=None, archive=None):
    stateful = data is not None
    require((stateful and kind == "node" and backups is not None and (offline ^ (manifest is not None)))
            or (not stateful and backups is None and not offline and manifest is None),
            "For data, supply --data, --backups and exactly one of --manifest or --offline.")
    require(output.parent.is_dir() and not output.exists() and not output.is_symlink(),
            "Choose a new output folder with an existing parent.")
    if stateful:
        separate(source, output, data, backups)
        if manifest is not None:
            separate(manifest, source, output, data, backups)
    else:
        separate(source, output)
    if public_list is not None:
        separate(public_list, source if kind == "static" else source / "public-web", output)
    if archive is not None:
        require(kind == "static" and archive.suffix.lower() == ".zip" and archive.parent.is_dir()
                and not archive.exists() and not archive.is_symlink(),
                "Choose a new .zip file outside the input and output folders.")
        separate(source, output, archive)

    run_id = uuid.uuid4().hex
    with exclusive(backups) if stateful else nullcontext():
        previous = None
        if stateful:
            state = backups / ".last-sync.json"
            atomic_json(state, {"runId": run_id, "backupComplete": False, "listComplete": False,
                                "syncComplete": False, "needsPublish": False})
            baseline = backups / ".last-published.json"
            if baseline.exists():
                previous = read_json(baseline)
                require(previous.get("project") == str(source.resolve()) and previous.get("confirmed") is True,
                        "Use a separate backup store for each site.")

        with tempfile.TemporaryDirectory(dir=output.parent, prefix=".anchor-stage-") as temp:
            bundle = Path(temp) / "site"
            root_relative = build(kind, source, bundle, public_list)
            if stateful:
                listing = snapshot(data, backups, run_id, manifest, previous)
                copy_verified(backups / run_id / "data", bundle / "seed-data", listing)
                require(inventory(data) == listing, "Data changed after backup. Stop and review.")

            package = inventory(bundle, bundle=True)
            bundle.rename(output)
            try:
                require(inventory(output, bundle=True) == package, "Final package verification failed.")
                if archive is not None:
                    website_zip(output, archive, package)
            except Exception:
                output.rename(bundle)
                raise

        if not stateful:
            return {"staged": True, "kind": kind, "files": len(package), "includesData": False,
                    "zipCreated": archive is not None, "rootRelativeUrls": root_relative}
        result = {"runId": run_id, "backupComplete": True, "listComplete": True,
                  "syncComplete": True, "needsPublish": previous is None or previous["package"] != package,
                  "files": len(listing), "confirmed": False, "rootRelativeUrls": root_relative}
        atomic_json(backups / run_id / "receipt.json",
                    {**result, "project": str(source.resolve()), "package": package, "data": listing})
        atomic_json(state, result)
        return result


def check(output, backups, run_id, *, confirm=False):
    separate(output, backups)
    with exclusive(backups):
        state = backups / ".last-sync.json"
        result = read_json(state)
        require(re.fullmatch("[0-9a-f]{32}", run_id) and result.get("runId") == run_id
                and result.get("confirmed") is False
                and all(result.get(k) is True for k in ("backupComplete", "listComplete", "syncComplete")),
                "Use the current successful run ID. Do not reuse an old receipt.")
        archive = backups / run_id
        regular(archive, directory=True)
        receipt = read_json(archive / "receipt.json")
        require(all(receipt.get(k) == v for k, v in result.items())
                and read_json(archive / "manifest.json") == {"complete": True, "files": receipt["data"]}
                and inventory(archive / "data") == receipt["data"]
                and inventory(output, bundle=True) == receipt["package"]
                and inventory(output / "seed-data") == receipt["data"],
                "The staged site, receipt or backup changed. Do not publish.")
        if confirm:
            require(result.get("needsPublish") is True, "No pending changes to confirm.")
            result.update(confirmed=True, needsPublish=False)
            atomic_json(backups / ".last-published.json", {**receipt, **result})
            atomic_json(state, result)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="kind", required=True)
    static = actions.add_parser("static", help="stage a public folder containing index.html")
    static.add_argument("--zip", type=Path, dest="archive", metavar="SITE.zip",
                        help="also create a verified website ZIP for a static host")
    cmd = actions.add_parser("node", help="stage a bundled Node app")
    for action in (static, cmd):
        action.add_argument("source", type=Path)
        action.add_argument("output", type=Path)
        action.add_argument("--public-list", type=Path,
                            help="check every public path against an approved JSON list")
    cmd.add_argument("--data", type=Path, help="reviewed, restore-ready data directory")
    cmd.add_argument("--backups", type=Path, help="private backup store for this site")
    group = cmd.add_mutually_exclusive_group()
    group.add_argument("--manifest", type=Path, help="independent source inventory for exported files")
    group.add_argument("--offline", action="store_true", help="data is the complete, stopped local source")
    for name in ("verify", "confirm"):
        cmd = actions.add_parser(name, help="recheck files" if name == "verify"
                                 else "record an already published and verified snapshot")
        cmd.add_argument("output", type=Path)
        cmd.add_argument("backups", type=Path)
        cmd.add_argument("run_id")

    args = parser.parse_args()
    if args.kind in ("verify", "confirm"):
        result = check(args.output, args.backups, args.run_id, confirm=args.kind == "confirm")
    else:
        result = prepare(**vars(args))
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except Stop as exc:
        sys.exit(f"Stopped: {exc}")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, zipfile.BadZipFile) as exc:
        # Keep paths, credentials and exported data out of automation logs.
        sys.exit(f"Stopped: {type(exc).__name__}. Check paths, input files and available storage.")
