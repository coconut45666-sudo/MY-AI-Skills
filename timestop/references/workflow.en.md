# Waiting in the current conversation

Pick a mechanism that the current host actually supplies.

| Mechanism | What to do | What it controls |
| --- | --- | --- |
| Skill only | Send a final numbered batch and stop. | The agent's choice to finish this turn. A partial reply may trigger another model turn. |
| Synchronous MCP elicitation | Wait for `timestop_ask_all` to return a complete answer set. | The outstanding tool call. Some hosts may run other calls concurrently. |
| Trusted local hooks | Confirm activation through local feedback from `TimeStop status`. | Supported events in this session. A hook can miss a hosted tool. |
| Integrated dispatch gate | Let the application handle every request and retry through its gate. | New requests using that gate, including retries explicitly routed through it. |

## A text batch

```text
[[TIMESTOP WAIT 2]]
1. Export format? A) PDF   B) HTML
2. Page title?
Reply in one message with one numbered answer per line.
```

A valid response might be `1. B` and `2. Field notes` on separate lines. The text hook checks numbering and nonempty values. Verify meaning before acting. If only one answer was sent and the host withheld it, the user needs to resend the complete group. A native form can retain valid fields in memory until submission.

## A second clarification

After an answer, use the blocking tool again or end with another text batch. Never use a prompt that returns while the user is still choosing. Normal form cancellation may return to the model once. To interrupt immediately, use the host Stop control.

## Evidence

Count new provider requests, per-response token records and tool activity separately. Report missing evidence as unknown. A spinner does not establish active inference. No observed events do not prove a zero bill. Never treat answers to a question as approval to send, publish, pay or delete.
