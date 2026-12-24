import json
import queue
import sys
import time

from host import disposable


def ask_all(h, tid, replies, wait=0):
    trace = len(h.evt)
    calls = []
    idle = None

    def handle(obj):
        nonlocal idle
        assert obj["method"] == "mcpServer/elicitation/request", obj["method"]
        p = obj["params"]
        assert p["threadId"] == tid and p["serverName"] == "timestop-native" and p["mode"] == "form"
        fields = p["requestedSchema"]
        assert set(fields["required"]) == set(fields["properties"])
        calls.append(fields["required"])
        assert len(calls) <= len(replies)
        if len(calls) == 1 and wait:
            mark = time.monotonic()
            deadline = mark + wait
            while time.monotonic() < deadline:
                try:
                    event = h.read(max(0.01, deadline - time.monotonic()))
                except queue.Empty:
                    break
                assert "id" not in event, event
                assert event["method"] not in (
                    "turn/started",
                    "thread/tokenUsage/updated",
                    "turn/completed",
                ), event
            idle = round(time.monotonic() - mark, 1)
        h.send({"id": obj["id"], "result": replies[len(calls) - 1]})

    mid = h.call(
        "mcpServer/tool/call",
        {
            "threadId": tid,
            "server": "timestop-native",
            "tool": "timestop_ask_all",
            "arguments": {"questions": ["颜色？", "格式？", "风格？"]},
        },
    )
    while True:
        msg = h.read()
        if "method" in msg:
            if "id" in msg:
                handle(msg)
        else:
            assert msg["id"] == mid and "error" not in msg and not msg["result"].get("isError"), msg
            result = json.loads(msg["result"]["content"][0]["text"])
            break
    assert not any(
        x["method"] in ("turn/started", "thread/tokenUsage/updated") for x in h.evt[trace:]
    )
    return calls, result, idle


def main(wait):
    with disposable() as h:
        tid = h.thread()
        servers = h.ask("mcpServerStatus/list", {"threadId": tid})["data"]
        assert any(
            s["name"] == "timestop-native" and "timestop_ask_all" in s["tools"] for s in servers
        )

        def accepted(answers):
            return {"action": "accept", "content": answers}

        calls, r, _ = ask_all(
            h, tid, [accepted(dict(q01="白", q02="  ", q03="简洁")), accepted(dict(q02="PDF"))]
        )
        assert calls == [["q01", "q02", "q03"], ["q02"]], calls
        assert r["state"] == "answered" and [a["answer"] for a in r["responses"]] == [
            "白",
            "PDF",
            "简洁",
        ]
        print("PASS   Codex MCP → three native fields / partial / missing only / batch", flush=True)
        for verb in ("cancel", "decline"):
            calls, r, _ = ask_all(h, tid, [{"action": verb, "content": None}])
            assert r["state"] == "cancelled" and len(calls) == 1 and "responses" not in r
        print("PASS   cancel and decline, no answers submitted", flush=True)
        if wait:
            print("Testing a long pending form for", wait, "seconds", flush=True)
            calls, r, t = ask_all(h, tid, [accepted(dict(q01="白", q02="PDF", q03="简洁"))], wait)
            assert r["state"] == "answered" and t >= wait
            print(
                "PASS   waiting",
                t,
                "seconds / no turn, model usage event or early tool result",
                flush=True,
            )


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
