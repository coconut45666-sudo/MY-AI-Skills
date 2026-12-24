# Testing the pause

[简体中文](TESTING.zh-CN.md) · [Setup](../GUIDE.md) · [Request gate](INTEGRATION.md)

A useful question is whether the host started another model request **between showing the questions and receiving the last required answer**. A pending spinner measures elapsed time. It cannot answer that question. The opening generation can already have consumed tokens. Continuing after a reply also uses tokens.

## Reproduce the tests

Run from this folder's parent, `timestop`. Python tests require 3.9+ with SQLite. The HTTP tests bind only to an ephemeral loopback port. The optional stdio test needs Node.js. The Codex integration harness requires a compatible local CLI on a POSIX system. Run it without Python optimization.

```sh
python3 -B -m unittest discover -s tests
node tests/mcp_client.mjs "$(command -v python3)"
python3 -B -u tests/run_codex.py --lang en
python3 -B -u tests/run_codex.py --lang zh-CN --seconds 335
```

The integration runner builds its own marketplace. It creates disposable HOME and CODEX_HOME directories, uses synthetic test prompts, enables the generated hooks only inside that temporary fixture and selects a scripted loopback Responses endpoint. The endpoint rejects authorization headers. It counts actual incoming HTTP requests, including unexpected attempts. Responses are predetermined. This exercises the real app-server, tool execution, schema transport and hook routing. It cannot measure live model compliance, cloud scheduling or billing. The script does not sign in to your account.

## Observed results for version 2.0.0

The reference system was Apple silicon macOS with Codex CLI `0.180.0-alpha.5.1`. The Python core was checked on 3.9, 3.12 and 3.13. No Windows, Linux or live Claude Code behavior is certified.

| Test | Observation |
| --- | --- |
| Hold a mixed form for 335 seconds | 0 new HTTP requests during the wait. The scripted model had already made the call that opened the form. |
| Submit one valid choice and one blank title | Only the title was requested again. No provider request until both fields were valid. Then exactly 1 new request. |
| Ask three times in one turn | All three retained the choice enum and an open field. Each explicit answer enabled the next model step. |
| Stop, restart and resume | Same thread ID and earlier conversation. The blocked ordinary message never appeared in the next model input. A second conversation stayed independent. |
| Text fallback | Partial, duplicate or blank numbered replies are blocked when a matching wait tag reaches the hook. Untagged free text is outside the rule. |
| Simulated exhausted quota | A structured 429 usage-limit failure set the hold. No automatic retry in this test profile. Explicit resume permitted another request. Generic 429 is insufficient. |
| Integrated dispatch gate | The already admitted request could finish. All 40 competing attempts under overlapping holds were stopped before HTTP. One request passed after release. Deliberately bypassing the gate reached the service. |
| Failure and recovery | Stale answers and quota checks could not unlock later holds. Crash recovery kept manual pause. A failed plugin switch restored the disposable prior registration. |

## Counterexamples you should check

Declining the form returned a tool result and caused a real follow-up request. A synthetic dynamic tool with the same name as an asynchronous question was denied after a form in the supported local path. The denial itself still let the model make another request. This synthetic route cannot establish coverage of a proprietary desktop prompt. A streaming call, a queued remote action, an independent agent, compaction or a retry hidden inside an SDK may keep working.

## Audit a local Codex conversation

Use the [audit command](../GUIDE.md#check-a-local-session) for one user-selected JSONL. It estimates a completed MCP wait from the reported duration. For asynchronous questions it matches the immediate return and the later answer by call ID. It filters to the same turn when available and deduplicates usage rows by response ID when present. A usage record immediately adjacent to an identified opening form call is separated as an opening boundary. Check that boundary before drawing conclusions. Timestamps describe event recording and can lag generation.

`reasoning_within_output` is part of `output_tokens`. Do not add the two. Cached input is likewise included in input. Tool completions can reflect work started earlier. Missing fields, unmatched answers, partial logs or an unsupported format can leave a metric unknown. Events from other threads and provider-side charges cannot be inferred. Keep your logs private.
