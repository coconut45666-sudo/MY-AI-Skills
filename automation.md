# Scheduled consolidation

Use an automation only when the user explicitly wants "upload and forget it".

## Recommended prompt body

```
Run the daily data consolidation for <project>. The user has explicitly authorized automatic republishing.

1. Run `python scripts/backup-online.py` — read-only snapshot to backups/live-backup-<timestamp>/.
2. Run `python scripts/sync-online-to-seed.py` — mirror live file state into seed-data/.
3. Read backups/.last-sync.json:
   - if `needsPublish` is true -> call workbuddy_sites_deploy with updateExistingApp:true,
     userAskedToPublish:true, installCmd:"", startCmd:"node dist-server/server.mjs",
     language:node, port:3000, the fixed appName/domainPrefix and the same directory.
     Verify homepage + /api/health + file list afterwards.
   - if false -> skip publishing (no unnecessary restart).
   - if `listComplete` is false -> do not publish; report the API problem.
4. Append the result to backups/consolidation-log.md.

Constraints: do not modify secrets, do not rerun npm build, keep the same share link,
stop and report on any failure — never retry publishing in a loop.
Also warn the user if password/report changes were detected, since those revert on republish.
```

## Schedule

```json
{ "rrule": "FREQ=DAILY;BYHOUR=2;BYMINUTE=0" }
```

Pick an off-peak hour. Shorten the interval only if the user accepts more frequent brief restarts.

## Idempotence

The chain must be safe to run repeatedly:
- no changes -> `needsPublish: false` -> no publish;
- new/deleted/archived files -> `needsPublish: true` -> publish once;
- API failure -> no deletion and no publish.

Test both branches in an isolated copy of `seed-data/` before enabling the automation.
