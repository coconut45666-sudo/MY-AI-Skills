# Data durability — what survives, what doesn't

## The two-state model

| State | Lives in | Changed by | Rebuild behavior |
| --- | --- | --- | --- |
| Publish package (includes `seed-data/`) | platform-side snapshot | republish only | persists |
| Runtime disk (`data-runtime/`) | inside sandbox | running app | replaced from publish package |

Writing a backup from inside the app writes to the runtime disk. It is lost with the original data. There is no path from the sandbox back into the publish package.

## Trigger matrix for a rebuild

| Trigger | Rebuild? | Notes |
| --- | --- | --- |
| Republish / "update live" | yes | runtime disk is restored from the new publish package |
| Delete the app | yes, permanent | data unrecoverable — export first |
| Platform maintenance / resource recycling / instance migration | possible, timing unknown | no public schedule |
| Idle instance recycling | possible | some runtimes suspend/wake; data may or may not persist |
| Normal visits, uploads, downloads, multiple users | no | just reads/writes |
| User closes browser / shuts down PC / changes device | no | server-side state is unaffected |

## Consistency rule

A snapshot is useful only if it matches the live state:

```
new file online  -> copy body into seed-data/objects + insert files row
deleted online   -> delete files row + remove body
archived online  -> update archived flag (otherwise the file "resurrects" in the normal list)
```

Deletion safety valves (all must pass before deleting anything from the snapshot):
1. every scope/archived list request returned HTTP 200;
2. the online list is non-empty;
3. the number of pending deletions is at most `max(3, snapshot_count / 2)`.

If any valve fails, skip deletion and report it — a partial API response must never wipe the snapshot.

## What is NOT covered by file sync

- Password changes: the accounts endpoint deliberately does not return password hashes.
- Daily reports / structured settings: not exported back into the seed database.
  On republish these revert to the snapshot state.
- Any data the app writes outside `data-runtime/` / `seed-data/` is not captured.

If the user frequently changes passwords or fills reports online, either extend the sync to those tables or migrate to a managed cloud database.

## Recommended cadence

- Run a read-only backup after every batch of important uploads.
- Run consolidation + republish only when `.last-sync.json` says `needsPublish: true`.
- For "set and forget", schedule the chain daily; shorten the interval if same-day loss is unacceptable.
- Keep at least the last 3 backup snapshots and the pre-change `seed-data` copies.
