"""Counterexample: a native-style tool that returns before any answer."""

import json
import uuid

from events import turn
from flow import Qs, ask, request_form
from local_provider import local


def run(expect_v1=False):
    with local() as (h, w):
        spec = {
            "type": "function",
            "name": "request_user_input_async",
            "description": "Synthetic local control: immediately return without waiting for a user.",
            "inputSchema": {
                "type": "object",
                "properties": {"questions": {"type": "array", "items": {"type": "string"}}},
                "required": ["questions"],
            },
        }
        r = h.ask(
            "thread/start",
            {
                "cwd": str(h.cwd),
                "sandbox": "read-only",
                "approvalPolicy": "on-request",
                "dynamicTools": [spec],
            },
        )
        assert r["modelProvider"] == "isolated"
        t = r["thread"]["id"]

        def late(data):
            assert "request_user_input_async" in str(data["tools"])
            return dict(
                type="function_call",
                id="fc_" + uuid.uuid4().hex,
                call_id="call_" + uuid.uuid4().hex,
                name=spec["name"],
                arguments=json.dumps(dict(questions=["Example?"])),
                status="completed",
            )

        def run_once(enabled):
            baseline = w.count
            w.plan = [late, "End scripted reply."]
            if enabled:
                turn(h, t, "开启时停")
            ask(h, t, "test native-like async")
            events = []
            exposed = False
            while True:
                msg = h.read(6)
                method = msg.get("method")
                if "id" in msg:
                    assert method == "item/tool/call" and msg["params"]["tool"] == spec["name"]
                    exposed = True
                    h.send(
                        {
                            "id": msg["id"],
                            "result": {
                                "contentItems": [
                                    {
                                        "type": "inputText",
                                        "text": "Question posted. User hasn't answered.",
                                    }
                                ],
                                "success": True,
                            },
                        }
                    )
                if method == "hook/completed":
                    item = msg["params"]["run"]
                    events.append((item["eventName"], item["status"]))
                if method == "turn/completed":
                    assert msg["params"]["turn"]["status"] == "completed"
                    break
            print(
                "enabled",
                enabled,
                "async tool reached",
                exposed,
                "requests",
                w.count - baseline,
                "preToolUse",
                [s for (k, s) in events if k == "preToolUse"],
                flush=True,
            )
            assert w.count == baseline + 2
            return exposed

        assert run_once(False)

        # Reproduce the exact routing pattern: engage a form once, then try the
        # native-style asynchronous question in that SAME model turn.
        def compatible(data):
            rq = request_form(data)
            rq["arguments"] = json.dumps({"questions": Qs})
            return rq

        w.plan = [compatible, late, "done"]
        count = w.count
        ask(h, t, "ask in a form, then attempt the async tool")
        active = False
        invoked = False
        while True:
            msg = h.read(8)
            method = msg.get("method")
            if method == "mcpServer/elicitation/request":
                active = True
                h.send(
                    {
                        "id": msg["id"],
                        "result": {"action": "accept", "content": {"q01": "A4", "q02": "PDF"}},
                    }
                )
            elif method == "item/tool/call":
                assert msg["params"]["tool"] == "request_user_input_async"
                invoked = True
                h.send(
                    {
                        "id": msg["id"],
                        "result": {
                            "contentItems": [
                                {
                                    "type": "inputText",
                                    "text": "Question posted but nobody answered.",
                                }
                            ],
                            "success": True,
                        },
                    }
                )
            elif method == "turn/completed":
                assert msg["params"]["turn"]["status"] == "completed"
                break
        print(
            "AFTER ONLY A FORM   native-style async tool reached:",
            invoked,
            "requests",
            w.count - count,
        )
        assert active and invoked == expect_v1 and w.count == count + 3
        assert not run_once(True)
        print("PASS   supported async tool route / denial still needs a follow-up request")
        return invoked


if __name__ == "__main__":
    run()
