# Integrate a host

[简体中文](INTEGRATION.zh-CN.md) · [Guide](../GUIDE.md) · [Tests](TESTING.md)

A portable skill guides the agent. Enforcing a pause requires a component on the model request path. Pick a mechanism and report only what that component can observe. Do not infer that the rest of a desktop application has stopped.

## Synchronous MCP

With a host that supports [MCP form elicitation](https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation), launch an absolute Python 3.9+ executable with the arguments `-B -E -s /absolute/path/to/timestop/scripts/mcp_bridge.py` over stdio. Add `--zh` for Chinese defaults. Use one server registration named `timestop-native`. No model credentials, listener or web page are needed. If a host needs a JSON entry, substitute real absolute paths in this example.

```json
{
  "mcpServers": {
    "timestop-native": {
      "command": "/absolute/path/to/python3",
      "args": ["-B", "-E", "-s", "/absolute/path/to/timestop/scripts/mcp_bridge.py"]
    }
  }
}
```

Invoke `timestop_ask_all` on its own, outside a yielding or parallel wrapper.

```json
{"language":"en","questions":[{"text":"Format?","options":["PDF","HTML"]},{"text":"Title?"}]}
```

- Supply 1–12 fields. Each choice has 2–12 distinct labels. A plain string is a legacy free-text field. Option labels become a string enum. Rendering is client-controlled.
- The bridge sends required keys `q01`, `q02` and so on. It keeps valid fields in process memory and asks only for missing ones. It discards partial answers when cancelled. Repeated malformed responses are bounded. A host can still impose a timeout.
- Accept only `state=answered` and the complete `responses` list. For unavailable, cancelled or incomplete forms, display the returned `final_message` and end the turn. Do not retry automatically. Never request credentials, approvals or secrets. The keyword guard is incomplete. Normal host logs can include submitted values.
- A pending call does not lock unrelated host paths. To enforce a broader pause, stop parallel dispatch in your own scheduler.

## Model dispatch gate for Python hosts

Make the bundled `scripts` folder importable by your application. Use a stable, non-secret ID scoped to the account, host and thread. All processes must use the same local state directory. No application is connected by merely copying this folder.

```python
from gate import Paused, TimeStop

gate = TimeStop("editor/account-a/thread-17")
gate.checkpoint("Parsed the source. Next, confirm the export format.")
questions = [{"text": "Format?", "options": ["PDF", "HTML"]}, "Title?"]
ticket = gate.ask(questions)
# Return to the UI. Keep ticket and questions with the host.
# When the user submits all answers in that UI:
gate.answer(ticket, questions, ["PDF", "Field notes"])

def attempt(send_one_stream):
    try:
        with gate.request():
            # Disable hidden retries. Consume the entire stream here.
            return list(send_one_stream())
    except Paused:
        return None  # Return to the local UI. Do not prompt a model.
```

Use `request()` at the last admission point before **each** attempt, retry, fallback, background call, compacting request or subagent generation. An earlier `status()` is advisory. Never send on storage or validation failure. A SQLite transaction serializes admissions, with one active reservation per session. A request accepted just before a pause can still be sent or finish. Interrupt that stream through the provider or host and verify termination. Do not report a cancellation as proof of zero cost.

| Event | Host action |
| --- | --- |
| Manual pause | `gate.pause()`, then interrupt outstanding work if supported. Only deliberate `gate.resume()` clears this hold. |
| Missing answers | `gate.ask(questions)` returns a ticket. Keep the original questions and ticket in the host. A complete matching `gate.answer(...)` clears only that group. |
| Confirmed quota failure | While still in the request context, capture `qid = gate.quota_hit(earliest_reset)["quota_id"]`. Use integer Unix seconds or `None`. Do not schedule a retry. |
| Availability | After a fresh, authorized non-model check, call `gate.quota_available(qid, verified=True)`. Stale IDs fail. Neither a clock tick nor a manual resume clears quota. |
| Process crash | A stale reservation stays occupied. After verifying the previous worker has really stopped, call `gate.recover(confirmed_stopped=True)`. A manual pause remains. Check external effects before resuming. |

`python3 -B scripts/control.py pause --session editor/account-a/thread-17` controls this integrated application with the default directory. Substitute `status` or `resume` as needed. This local CLI never calls a model and does not pause an unmodified Codex client. The Codex and Claude plugins use separate event records. They do not automatically route model traffic through this gate.

## Storage

Local state uses `timestop-v2.sqlite3`. Defaults are `~/Library/Application Support/TimeStop/Portable` on macOS, `%LOCALAPPDATA%\TimeStop` on Windows, and `$XDG_STATE_HOME/timestop` or `~/.local/state/timestop` elsewhere. Hooks prefer the host's plugin data directory, then `hooks/<host>` under the default. Use local, private storage. The database is unencrypted. Session keys and question batches are hashed. Hashing does not protect guessable text. Checkpoints are explicit plain text, limited to 2,048 characters. Never include secrets. Do not delete the database to resume work. It may hold other sessions.
