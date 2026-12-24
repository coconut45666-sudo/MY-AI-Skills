"""Integration tests using actual local Codex and a deterministic loopback Responses endpoint."""

import sys

from events import turn
from flow import ask, request_form, run_form
from forms import main as exercise_forms
from local_provider import local, state


def command(h, w, t, prompt, expect=None):
    count = w.count
    events = turn(h, t, prompt)
    # Codex may deliver a previous turn's PostModelRequest or usage notification late.
    # Correlate by turn ID and independently check all HTTP requests to the provider.
    current = events[-1]["params"]["turn"]["id"]
    runs = [
        e["params"]["run"]
        for e in events
        if e["method"] == "hook/completed" and e["params"]["turnId"] == current
    ]
    assert all(z["status"] == "completed" for z in runs if z["eventName"] == "sessionStart")
    runs = [z for z in runs if z["eventName"] != "sessionStart"]
    assert (
        len(runs) == 1
        and runs[0]["eventName"] == "userPromptSubmit"
        and runs[0]["status"] == "blocked"
    ), [(z["eventName"], z["status"], str(z.get("entries"))[:140]) for z in runs]
    assert events[-1]["params"]["turn"]["status"] == "completed"
    usage = [
        e["params"]
        for e in events
        if e["method"] == "thread/tokenUsage/updated" and e["params"].get("turnId") == current
    ]
    assert w.count == count and not usage, (current, count, w.count, usage)
    if expect:
        assert expect in str(runs[0]["entries"]), runs[0]["entries"]


def stop(h, t, turnid):
    h.ask("turn/interrupt", {"threadId": t, "turnId": turnid})

    def find():
        return [
            o
            for o in h.evt
            if o["method"] == "turn/completed" and o["params"]["turn"]["id"] == turnid
        ]

    while not find():
        h.read(5)
    assert find()[-1]["params"]["turn"]["status"] == "interrupted"
    assert state(h, t)["manual"]


def full(wait=0):
    with local() as (h, w):
        # No test environment credentials are available to this child.
        t = h.thread()
        w.plan = ["阶段一完成"]
        turn(h, t, "先完成阶段一")
        assert state(h, t) is None and w.count == 1
        command(h, w, t, "开启时停", "开启")
        w.plan = ["wait"]
        turnid = ask(h, t, "继续阶段二")
        assert w.got.wait(6)
        stop(h, t, turnid)
        w.release.set()
        assert w.count == 2 and state(h, t)["interrupted"] == 1
        command(h, w, t, "不应重放此消息", "仍在等待")
        command(h, w, t, "时停状态", "已锁住")
        command(h, w, t, "开启时停", "继续")
        assert state(h, t)["manual"] is True
        h.close()
        h.run()
        res = h.ask(
            "thread/resume",
            dict(threadId=t, cwd=str(h.cwd), sandbox="read-only", approvalPolicy="on-request"),
        )
        assert res["thread"]["id"] == t and res["modelProvider"] == "isolated"
        command(h, w, t, "时停状态", "已锁住")
        w.plan = ["第二步完成"]
        turn(h, t, "继续")
        assert w.count == 3 and not state(h, t)["manual"]
        body = str(w.requests[-1]["input"])
        assert all(x in body for x in ("先完成阶段一", "阶段一完成", "继续阶段二", "继续"))
        assert "不应重放此消息" not in body and "开启时停" not in body
        print(
            "PASS   existing thread / native stop / block accidental input / process restart / resume same ID with context"
        )

        other = h.thread()
        w.plan = ["其他任务"]
        turn(h, other, "普通输入")
        assert "TimeStop 已在本对话开启" not in str(w.requests[-1]["input"])
        assert not state(h, other)
        command(h, w, t, "时停文字", "文字提问")
        w.plan = ["【时停待答 2】\n1. 颜色？\n2. 文件类型？"]
        x = turn(h, t, "制作报告，先提问")
        assert state(h, t)["pending"] == 2
        assert any(
            a["method"] == "hook/completed" and a["params"]["run"]["status"] == "stopped" for a in x
        )
        count = w.count
        command(h, w, t, "1. 红色", "答全")
        command(h, w, t, "1. 红色\n2.   ", "答全")
        command(h, w, t, "继续", "答全")
        assert state(h, t)["pending"] == 2 and w.count == count
        w.plan = ["回答有效"]
        turn(h, t, "1. 紫色\n2. PDF")
        assert w.count == count + 1 and state(h, t)["pending"] == 0
        assert "红色" not in str(w.requests[-1]["input"]) and "紫色" in str(w.requests[-1]["input"])
        print(
            "PASS   untouched second thread / Stop hook / partial and blank replies filtered / exactly one request for full answer"
        )

        w.plan = ["quota"]
        x = turn(h, t, "额度测试")
        assert x[-1]["params"]["turn"]["status"] == "failed" and state(h, t)["limit"]
        count = w.count
        command(h, w, t, "启动下一步", "额度恢复")
        command(h, w, t, "时停状态", "额度限制")
        assert w.count == count and not w.plan
        w.plan = ["额度恢复后按明确要求继续"]
        turn(h, t, "继续：补充要求")
        assert w.count == count + 1 and not state(h, t)["limit"]
        command(h, w, t, "关闭时停", "已关闭")
        assert not state(h, t)
        print("PASS   usage_limit_reached HTTP 429 / no retry / user resume / opt-out")

        t = h.thread()
        command(h, w, t, "开启时停")
        run_form(h, w, t, delay=wait, verbose=False)
        if wait:
            print("PASS  ", wait, "s measured provider silence with outstanding native form")
        w.plan = [request_form]
        x = ask(h, t, "中断弹窗")
        while True:
            event = h.read(5)
            if event.get("method") == "mcpServer/elicitation/request":
                break
            assert event.get("method") != "turn/completed", event
        count = w.count
        stop(h, t, x)
        command(h, w, t, "此输入不应重发", "仍在等待")
        assert count == w.count
        w.plan = [request_form, "恢复成功"]
        x = ask(h, t, "继续")
        answered = False
        while True:
            p = h.read(5)
            if p.get("method") == "mcpServer/elicitation/request":
                assert not answered
                h.send(
                    dict(
                        id=p["id"], result=dict(action="accept", content=dict(q01="A4", q02="PDF"))
                    )
                )
                answered = True
            if p.get("method") == "turn/completed":
                assert p["params"]["turn"]["id"] == x
                break
        assert w.count == count + 2 and answered
        print("PASS   interrupt while asking / no stranded form / new form after explicit resume")
        assert not w.plan
        print("PASS   no extra requests or queued test replies")


if __name__ == "__main__":
    full(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    exercise_forms(0)
