# Repeatable update checks

Use this only for a Node app with a tested snapshot restore. The [snapshot guide](data-durability.md) describes the input data and inventory. Static sites without runtime data can follow the [normal publishing steps](publish-adaptations.md).

Run a schedule only if requested. Backing up and publishing are separate permissions. The local helper never schedules tasks, contacts a website or publishes. Keep automatic publication off if write activity, permissions or restoration cannot be verified.

## One update

Use a single runner for the site. Use new export and staging directories each time. Keep the same private backup store for that site.

1. Confirm the target and pause writes or take a consistent snapshot. Run the app's authorized export. Stop on a missing credential, nonzero exit, incomplete page, failed download, unverified inventory or unsafe data. Keep the full private export out of the staged site.
2. Run `python scripts/stage-site.py node PROJECT NEW_DIR --data EXPORT --backups STORE --manifest INVENTORY.json`. It creates a separate backup, then syncs the verified contents to a fresh package. **Stop on any nonzero exit**, missing output or malformed JSON. Never fall back to a previous result.
3. Parse the JSON from **this process**. Require a fresh `runId`, `confirmed: false` and all three of `backupComplete`, `listComplete` and `syncComplete` set to boolean true. Otherwise stop. No old state file or existing staging folder proves this run succeeded.
4. Only now check `needsPublish`. If false, stop without a restart. If it is anything other than boolean true, stop and report the invalid result. The first verified package has no comparison baseline. Later runs compare the entire package to the last confirmed one, including code and data.
5. Test startup and restoration on an isolated copy. Verify the intended public files and private access boundaries. Immediately before publishing, run `python scripts/stage-site.py verify NEW_DIR STORE RUN_ID` with the ID from step 3. Require a zero exit and the same JSON. Ensure writes stayed paused and the target and authorization still match.
6. Publish **only NEW_DIR** once through the authorized host that accepts this bundle. If publication fails or its status is uncertain, investigate before retrying. Never republish in a loop.
7. Check the returned URL, content, uploads and permissions. Only after confirmed online success run `python scripts/stage-site.py confirm NEW_DIR STORE RUN_ID`. This records the comparison baseline locally. Resume writes, retain the prior snapshot and keep any logs free of sensitive data.

`STORE/.last-sync.json` tracks the current run. `STORE/.last-published.json` changes only on confirmation. An unconfirmed package remains pending even if the next export is identical. If a job is interrupted, verify that no runner is active and inspect the stage and backup before clearing a leftover `.anchor-lock`. Start fresh after a failure.

A schedule cannot protect changes that occur after the last successful snapshot. Plan storage for retained versions and test the failure, no-change and changed-content cases before enabling hands-off updates.
