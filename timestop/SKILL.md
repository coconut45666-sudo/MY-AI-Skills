---
name: timestop
description: Use when a user requests TimeStop, 时停, pausing work for all answers, a manual pause or checkpointed resume. Group blocking questions, preserve choices and finish the turn when a verified synchronous wait is unavailable. Do not trigger for ordinary discussion of usage or time.
---

# TimeStop

Requires a host that loads Agent Skills. Optional local adapters require Python 3.9+ with SQLite. Real request blocking requires host cooperation.

Use the user's language. For Chinese guidance see [中文流程](references/workflow.zh-CN.md). Stay in the current conversation. Do not start a second agent, helper model, scheduled task or background loop.

## Before work

1. Select the strongest mechanism actually available for this turn. A model dispatch gate can stop new calls routed through it. A synchronous MCP form can keep a single tool call pending. A skill alone can ask and end the turn. Never imply that reading this file activated a hook or a global lock.
2. Apply the same question policy to **every** later clarification in this conversation, including after a tool result or a context change. Do not switch to a non-blocking question tool.
3. At a completed milestone, keep one brief public checkpoint in the conversation with verified results, unresolved work and the next action. Do not expose hidden reasoning, copy credentials, or spend an extra model call on a checkpoint after stopping.

## When input is needed

- Collect all decisions needed now. Preserve suggested choices and the user's language. Never solicit secrets or substitute this flow for a host approval, login or safety prompt.
- If a single, blocking `timestop_ask_all` tool is available and supports choices, call it alone. Pass e.g. `{"language":"en","questions":[{"text":"Format?","options":["PDF","HTML"]},{"text":"Title?"}]}`. Do not use an async wrapper, time slicing, an early yield or a parallel call. If the wrapper may yield before a reply, use the text path.
- Continue only after a complete `state=answered` result. Answers resolve those questions only. If declined, timed out, unavailable, interrupted or incomplete, do no further work. End this turn with the outstanding questions. If sensitive, direct the user to the official secure flow.
- **Portable text path**. Use a final message. First line exactly `[[TIMESTOP WAIT N]]` or `【时停待答 N】` with N replaced by the count (1–12). Then list numbered questions with lettered choices and invite a single numbered reply, one answer per line. End the turn immediately. No more tools, sleep, progress messages, timers, checks or retries.
- If the host forwards a partial reply, ask only for the missing information and finish again. This additional turn can consume tokens. Never infer that silence, an incomplete answer or “continue” resolved a required question.

## Stop and resume

- When the user asks to pause, stop issuing actions. End the current turn with only a brief checkpoint if possible. An immediate in-flight interrupt requires the host's own Stop control. Do not kill processes or claim to freeze the provider.
- If the host reports exhausted quota, leave the existing checkpoint and stop. Do not poll, switch accounts, purchase credit or queue messages. Resume only with verified availability and authorization. Never clear a manual hold just because a limit reset.
- On explicit resume, check unanswered decisions and actual file or external state before continuing. Avoid repeating writes, deployments, payments or communications. Keep the original constraints.
- When the user disables TimeStop, finish the pending pause workflow and stop applying it. Never claim success for an unverified local command. See [capabilities and examples](references/workflow.en.md).
