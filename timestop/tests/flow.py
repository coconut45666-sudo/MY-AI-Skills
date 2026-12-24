import json
import queue
import time
import uuid

from events import turn
from local_provider import local, state

Qs = ["你希望采用哪种版式？", "你需要哪种文件格式？"]


def request_form(data):
    target = next(t for t in data["tools"] if t.get("name") == "mcp__timestop_native")
    assert target["tools"][0]["name"] == "timestop_ask_all"
    return dict(
        type="function_call",
        id="fc_" + uuid.uuid4().hex,
        call_id="call_" + uuid.uuid4().hex,
        namespace=target["name"],
        name="timestop_ask_all",
        arguments=json.dumps(
            {"questions": [{"text": Qs[0], "options": ["A4", "A5", "B5"]}, Qs[1]]},
            ensure_ascii=False,
        ),
        status="completed",
    )


def ask(h, t, msg):
    return h.ask(
        "turn/start", {"threadId": t, "input": [{"type": "text", "text": msg, "text_elements": []}]}
    )["turn"]["id"]


def run_form(h, w, t, delay=0, verbose=True):
    before = w.count
    w.plan.extend([request_form, "已收到两项答案。"])
    turnID = ask(h, t, "设计文件前请先向我确认两件事。")
    count = 0
    while True:
        p = h.read(5)
        meth = p.get("method", "")
        params = p.get("params", {})
        if verbose:
            print(
                meth,
                str(params.get("item", params.get("error", "")))[:200],
                str(params.get("run", {}).get("status", ""))[:10],
            )
        if "id" in p:
            if meth in ("item/tool/requestApproval", "mcpServer/tool/requestApproval"):
                # Only the known, non-networking test form on the isolated provider.
                assert "timestop" in str(p).lower(), p
                h.send({"id": p["id"], "result": {"decision": "accept"}})
                continue
            assert meth == "mcpServer/elicitation/request", str(p)[:300]
            assert params["threadId"] == t and params["serverName"] == "timestop-native"
            assert params.get("turnId") in (None, turnID)
            count += 1
            assert w.count == before + 1
            if count == 1:
                assert params["requestedSchema"]["required"] == ["q01", "q02"]
                assert params["requestedSchema"]["properties"]["q01"]["enum"] == ["A4", "A5", "B5"]
                assert "enum" not in params["requestedSchema"]["properties"]["q02"]
                assert state(h, t)["form"]
                if delay:
                    until = time.monotonic() + delay
                    while time.monotonic() < until:
                        try:
                            a = h.read(max(0.01, until - time.monotonic()))
                        except queue.Empty:
                            break
                        assert "id" not in a and a["method"] not in (
                            "turn/completed",
                            "turn/started",
                            "thread/tokenUsage/updated",
                        ), a
                    assert w.count == before + 1
                answer = {"q01": "A4", "q02": "  "}
            else:
                assert count == 2 and params["requestedSchema"]["required"] == ["q02"]
                answer = {"q02": "PDF"}
            h.send({"id": p["id"], "result": {"action": "accept", "content": answer}})
        if meth == "turn/completed":
            assert params["turn"]["id"] == turnID and params["turn"]["status"] == "completed"
            break
    if verbose:
        print("post input", str(w.requests[-1].get("input", [])[-1:])[:360])
    assert count == 2 and w.count == before + 2, (count, w.count, before)
    assert "A4" in str(w.requests[-1]["input"]) and "PDF" in str(w.requests[-1]["input"])
    assert (
        not state(h, t)["manual"]
        and state(h, t)["seen"] == 2
        and not state(h, t)["form"]
        and state(h, t)["during"] == 0
    )
    print(
        "PASS   live Codex turn → native form / incomplete / complete → 1 additional provider request",
        flush=True,
    )


if __name__ == "__main__":
    with local() as (h, w):
        t = h.thread()
        turn(h, t, "开启时停")
        run_form(h, w, t, verbose=False)
