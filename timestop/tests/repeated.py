"""Real Codex event routing against scripted local Responses, including a counterexample."""

import queue
import time

from events import turn
from flow import ask, request_form
from local_provider import local, state


def repeated():
    with local() as (h, w):
        t = h.thread()
        # Existing chat, no activation command. The first actual tool event opts this thread into the hook.
        w.plan = ["old task"]
        turn(h, t, "existing task")
        assert state(h, t) is None
        checkpoint = w.count
        w.plan = [request_form, request_form, request_form, "end of test"]
        x = ask(h, t, "Three questions in the same turn")
        batches = 0
        while True:
            evt = h.read(8)
            typ = evt["method"]
            if "id" in evt:
                assert typ == "mcpServer/elicitation/request"
                p = evt["params"]
                assert p["threadId"] == t and p["turnId"] in (x, None)
                schema = p["requestedSchema"]
                assert schema["properties"]["q01"]["enum"] == ["A4", "A5", "B5"]
                assert "enum" not in schema["properties"]["q02"]
                batches += 1
                before = w.count
                assert w.count == checkpoint + batches
                snap = state(h, t)
                assert snap["form"] and snap["forms"] == batches
                # Observe a real wait without polling the provider.
                deadline = time.monotonic() + 1.15
                while time.monotonic() < deadline:
                    try:
                        extra = h.read(max(0.01, deadline - time.monotonic()))
                    except queue.Empty:
                        break
                    assert "id" not in extra and extra.get("method") not in (
                        "turn/completed",
                        "turn/started",
                    )
                assert w.count == before
                h.send(
                    dict(
                        id=evt["id"],
                        result=dict(action="accept", content=dict(q01="A4", q02=f"r{batches}")),
                    )
                )
            if typ == "turn/completed":
                assert (
                    evt["params"]["turn"]["id"] == x
                    and evt["params"]["turn"]["status"] == "completed"
                )
                break
        s = state(h, t)
        assert (
            batches == 3
            and w.count - checkpoint == 4
            and s["forms"] == 3
            and not s["form"]
            and not s["during"]
        )
        w.plan = ["next turn under protection"]
        turn(h, t, "One more step")
        assert "timestop_ask_all" in str(w.requests[-1]["input"])
        assert any(
            "TimeStop 已在本对话开启" in str(x) or "TimeStop is active" in str(x)
            for x in w.requests[-1]["input"]
        )
        print(
            "PASS   auto-arm from first form / 3 mixed forms in the SAME turn / no extra provider calls / protected next turn"
        )

        before = w.count
        w.plan = [request_form, "【时停待答 2】\n1. 版式？\n2. 格式？"]
        x = ask(h, t, "Decline this form")
        while True:
            evt = h.read(8)
            if "id" in evt:
                assert evt["method"] == "mcpServer/elicitation/request"
                h.send(dict(id=evt["id"], result=dict(action="decline", content=None)))
            if evt["method"] == "turn/completed":
                break
        # A normal cancellation returns a tool result. Model wrap-up can cost another request.
        assert state(h, t)["pending"] == 2 and w.count == before + 2
        assert state(h, t)["during"] >= 1
        turn(h, t, "1. A4")
        assert w.count == before + 2
        print(
            "PASS   negative control: declining permits one real wrap-up request; diagnostic counts it; partial follow-up blocked"
        )
        w.plan = ["done"]
        turn(h, t, "1. A4\n2. PDF")
        assert not state(h, t)["pending"]

        # The hook cannot police an untagged question in free-form text without guessing.
        w.plan = ["Plain, untagged question?"]
        turn(h, t, "Adversarial untagged output")
        assert not state(h, t)["pending"]
        print(
            "PASS   control: no false claim of coverage for untagged output or host-only asynchronous prompts"
        )


if __name__ == "__main__":
    repeated()
