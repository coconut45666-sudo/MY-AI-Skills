# What a rebuild restores

| Where the data lives | What happens on a fresh start |
| --- | --- |
| Static files in the last successfully published package | The published pages and bundled assets can be served again. Keep a source copy outside the platform. |
| `seed-data/` included with a server | An app with a compatible first-boot restore can recreate its initial snapshot. A folder alone cannot implement restoration. |
| The running sandbox only | Uploads, edits and deletions can be lost. Older files or passwords can return. A backup on that disk can disappear too. |
| Browser storage | Typically visible only to that browser profile. It cannot by itself share data with other visitors. |
| External storage or an independent export | Follow that system's retention and restore rules. Publishing does not automatically import an export. |

An update or platform reset can replace the runtime disk. The URL might still open even if the content has reverted.

## Before updating a site with changing data

1. Find the authoritative store for database rows, uploads, permissions and settings. Identify what changed since the last working version.
2. Pause writes during export and update, or use a consistent snapshot and reconcile later changes. Stop if the gap risks losing important work.
3. Use the app's supported export. Check all pages, counts, errors and file bodies. Keep the complete, private backup outside the sandbox and the upload directory. If an exporter requires credentials, supply them privately and stop if missing. The local helper cannot fetch remote state.
4. Restore into a disposable workspace. Compare representative data, file hashes, login and permissions. For SQLite use [SQLite's backup API](https://www.sqlite.org/backup.html) or a cleanly closed, checkpointed copy. Never discard journal files to force a clean state.
5. Prepare only the reviewed data the app can safely restore. Keep credentials, active sessions, private exports and unrelated data out of the package. If the app has no safe restore procedure, stop before updating it.
6. Verify the new package starts from the intended snapshot and leaves an existing runtime alone. After an authorized update, check the hosted content and permissions before resuming writes. Preserve the previous working version.

## Optional local helper for a Node app with a seed restore

Use this only if the server actually restores `seed-data/` on an empty runtime. Bring a **reviewed, restore-ready directory** in the app's own format. The helper treats files as bytes. It cannot infer database relationships, spot all sensitive content or implement the importer for you.

Run from `anchor/`. Replace uppercase arguments with actual paths. Project, export, new output, private backup store and manifest must be separate. Use one private store per site.

```sh
python scripts/stage-site.py node PROJECT NEW_DIR --data EXPORT --backups STORE --manifest INVENTORY.json
```

For a remote export, the trusted source or its exporter must provide a complete, independent inventory of the approved data. Each key is a case-sensitive path relative to `EXPORT` using `/`. Each value is the SHA-256 of the file bytes. For a file containing exactly `abc` with no newline, the inventory is

```json
{
  "complete": true,
  "files": {
    "notes/hello.txt": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
  }
}
```

Do not manufacture a success manifest from a possibly partial download. If your app provides a different verified backup format, use its own restore workflow. For a **complete local source** you control directly and have stopped, use `--offline` instead of `--manifest INVENTORY.json`. Never use this shortcut for a download or a stale copy.

The helper hashes every file on every run, including unchanged names and sizes. It rejects an empty inventory, missing or extra files, digest mismatches, changes during copying, links, common private filenames and a loss of more than half the last confirmed paths. Check surprising deletions manually. A complete backup lives under `STORE/RUN_ID/data/`, outside the staged site. Earlier copies are retained. The staged site receives a separately verified copy under `seed-data/`. A failed run never authorizes publication.

Complete [the run checks](automation.md) before and after publishing. Keep an independent, protected copy of the last known good snapshot. If the helper is incompatible with your layout, preserve the same checks in an app-specific procedure.

## If data is already missing

Avoid another publish while investigating. Preserve what is still accessible, identify the last working package and inspect independent exports. Restore into a copy first. If the only copy was on the old runtime disk, Anchor cannot recover it from the URL.
