"""Offline tests for the portable agent controls. No accounts or real transcripts."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit import analyze, stamp
from gate import Paused, TimeStop
from hooks import ASK_NAMES, ASYNC_NAMES, handle
from mcp_bridge import TOOL, Server
from package_plugin import build
from storage import Store

ROOT = Path(__file__).resolve().parents[1]

BATCH = [{"text": "Choose", "options": ["Blue", "Orange"]}, "Notes"]


class Temp(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix="TS sample ")
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.g = TimeStop("A", self.root)


class Dispatch(Temp):
    def test_multi_hold(self):
        ticket = self.g.ask(BATCH)
        self.g.pause()
        qid = self.g.quota_hit()["quota_id"]
        self.g.quota_available(qid, verified=False)
        self.assertEqual(self.g.status()["holds"], ["manual", "pending", "quota"])
        self.g.quota_available(qid, verified=True)
        self.assertEqual(self.g.status()["holds"], ["manual", "pending"])
        self.g.resume()
        self.assertEqual(self.g.status()["holds"], ["pending"])
        for values in (
            ["Blue"],
            ["Red", "ok"],
            ["Blue", " "],
            [None, "ok"],
            "no",
            ["Blue", "x", "y"],
        ):
            with self.subTest(values=values), self.assertRaises(Paused):
                self.g.answer(ticket, BATCH, values)
        with self.assertRaises(Paused):
            self.g.answer(ticket, ["a", "b"], ["x", "y"])
        with self.assertRaises(Paused):
            self.g.ask(BATCH)
        self.g.answer(ticket, BATCH, ["Blue", "User text not stored"])
        self.assertTrue(self.g.status()["allowed"])
        with self.assertRaises(Paused):
            self.g.answer(ticket, BATCH, ["Blue", "ok"])
        self.assertNotIn(b"User text not stored", self.g.store.path.read_bytes())

    def test_manual_while_running(self):
        sent = []
        with self.g.request():
            sent.append(True)
            self.g.pause()
            self.assertTrue(self.g.status()["in_flight"])
            with self.assertRaises(Paused):
                with self.g.request():
                    sent.append(True)
        self.assertFalse(self.g.status()["in_flight"])
        self.assertFalse(self.g.status()["allowed"])
        self.assertEqual(len(sent), 1)

    def test_gate_on_other_process(self):
        self.g.pause()
        code = "from gate import TimeStop,Paused\nimport sys\ntry:\n with TimeStop('A',sys.argv[1]).request():raise SystemExit(3)\nexcept Paused: pass"
        subprocess.run(
            [sys.executable, "-B", "-c", code, str(self.root)], cwd=ROOT / "scripts", check=True
        )
        self.assertEqual(self.g.status()["attempts"], 0)

    def test_no_dispatch_until_every_release(self):
        sent = []

        def attempt(n):
            try:
                with TimeStop("A", self.root).request():
                    sent.append(n)
            except Paused:
                return

        self.g.pause()
        qid = self.g.quota_hit()["quota_id"]
        b = self.g.ask(BATCH)
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(attempt, range(24)))
        self.g.resume()
        attempt(30)
        self.g.answer(b, BATCH, ["Orange", "ok"])
        attempt(31)
        self.assertEqual(sent, [])
        self.g.quota_available(qid, verified=True)
        attempt(32)
        self.assertEqual(sent, [32])
        self.assertEqual(self.g.status()["attempts"], 1)

    def test_earliest_reset(self):
        self.g.quota_hit(int(time.time()) + 60)
        qid = self.g.quota_hit()["quota_id"]
        self.assertFalse(self.g.quota_available(qid, verified=True)["allowed"])
        with self.assertRaises(ValueError):
            self.g.quota_hit(-5)

    def test_stale_quota_check(self):
        older = self.g.quota_hit()["quota_id"]
        new = self.g.quota_hit()["quota_id"]
        with self.assertRaises(Paused):
            self.g.quota_available(older, verified=True)
        self.assertFalse(self.g.status()["allowed"])
        self.assertTrue(self.g.quota_available(new, verified=True)["allowed"])
        with self.assertRaises(Paused):
            self.g.quota_available(new, verified=True)

    def test_crash(self):
        code = "from gate import TimeStop\nimport os,sys\ng=TimeStop('A',sys.argv[1]);g.checkpoint('step 1 done')\nwith g.request():os._exit(0)"
        subprocess.run(
            [sys.executable, "-B", "-c", code, str(self.root)], cwd=ROOT / "scripts", check=True
        )
        self.assertTrue(self.g.status()["in_flight"])
        with self.assertRaises(Paused):
            self.g.recover(confirmed_stopped=False)
        self.g.recover(confirmed_stopped=True)
        self.assertFalse(self.g.status()["allowed"])
        self.g.resume()
        self.assertEqual(self.g.status()["checkpoint"], "step 1 done")
        self.assertTrue(self.g.status()["allowed"])

    def test_failed_transport(self):
        with self.assertRaises(ValueError):
            with self.g.request():
                raise ValueError("provider failed")
        self.assertTrue(self.g.status()["allowed"])

    def test_sessions(self):
        self.g.pause()
        other = TimeStop("B", self.root)
        with other.request():
            pass
        self.assertFalse(self.g.status()["allowed"])
        self.assertEqual(other.status()["attempts"], 1)
        with self.assertRaises(ValueError):
            TimeStop("", self.root)

    def test_symlink(self):
        if os.name == "nt":
            self.skipTest("Windows symlink privileges vary")
        file = self.root / "file"
        file.write_text("safe")
        self.g.store.path.symlink_to(file)
        with self.assertRaises(OSError):
            self.g.pause()
        self.assertEqual(file.read_text(), "safe")

    def test_alternate_locales(self):
        for lang, word in (("en", "TimeStop"), ("zh-CN", "控制器")):
            env = dict(
                os.environ,
                HOME=str(self.root),
                XDG_STATE_HOME=str(self.root),
                LOCALAPPDATA=str(self.root),
                USERPROFILE=str(self.root),
            )
            ret = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(ROOT / "scripts/control.py"),
                    "pause",
                    "--session",
                    "demo",
                    "--lang",
                    lang,
                ],
                env=env,
                stdout=subprocess.PIPE,
                check=True,
            )
            self.assertIn(word, ret.stdout.decode("utf-8"))


class Protocol(unittest.TestCase):
    def setUp(self):
        self.out = []
        self.s = Server(self.out.append)
        self.initialize({"form": {}})

    def initialize(self, cap, version="2025-11-25"):
        self.send(
            "initialize", 1, {"protocolVersion": version, "capabilities": {"elicitation": cap}}
        )

    def send(self, m, i, p):
        self.s.handle({"jsonrpc": "2.0", "id": i, "method": m, "params": p})

    def call(self, qs=BATCH, ident=2):
        self.send("tools/call", ident, {"name": TOOL, "arguments": {"questions": qs}})

    def reply(self, ans, mode="accept", form=None):
        self.s.handle(
            {
                "jsonrpc": "2.0",
                "id": form or self.s.form,
                "result": {"action": mode, "content": ans},
            }
        )

    def result(self):
        return json.loads(self.out[-1]["result"]["content"][0]["text"])

    def test_legacy(self):
        self.call(["Question"])
        self.reply({"q01": "OK"})
        self.assertEqual(self.result()["state"], "answered")

    def test_form(self):
        self.call()
        schema = self.out[-1]["params"]["requestedSchema"]
        self.assertEqual(schema["properties"]["q01"]["enum"], ["Blue", "Orange"])
        self.assertEqual(set(schema["required"]), {"q01", "q02"})
        self.assertNotIn("enum", schema["properties"]["q02"])
        first = self.s.form
        self.reply({"q01": "Not an option", "q02": "free"})
        self.assertEqual(self.out[-1]["params"]["requestedSchema"]["required"], ["q01"])
        self.reply({"q01": "Blue"}, form=first)
        self.assertEqual(self.out[-1]["method"], "elicitation/create")
        self.reply({"q01": "Orange", "q02": "overwrite"})
        self.assertEqual([r["answer"] for r in self.result()["responses"]], ["Orange", "free"])
        self.assertFalse(self.s.answers)

    def test_messages_and_decline(self):
        for m in ("cancel", "decline"):
            self.call()
            self.reply({"q01": "Blue"})
            self.reply({}, m)
            result = self.result()
            self.assertEqual(result["state"], "cancelled")
            self.assertTrue(result["final_message"].startswith("[[TIMESTOP WAIT 2]]"))
            self.assertNotIn("responses", result)

    def test_no_form(self):
        self.s = Server(self.out.append)
        self.initialize({"url": {}})
        self.call([{"text": "颜色？", "options": ["绿", "蓝"]}])
        self.assertEqual(self.result()["state"], "form_unavailable")
        self.assertIn("B) 蓝", self.result()["final_message"])

    def test_bad_batches(self):
        for q in (
            [],
            [""],
            [{}],
            ["q"] * 13,
            ["x" * 301],
            ["a\nb"],
            [{"text": "a", "options": ["x"]}],
            [{"text": "a", "options": ["x", "X"]}],
        ):
            self.call(q)
            self.assertEqual(self.result()["state"], "invalid")

    def test_sensitive(self):
        for q in ("你的密码", "verification OTP", "API key?", "私钥", "seed phrase?"):
            self.call([q])
            self.assertEqual(self.result()["state"], "sensitive")
            self.assertNotIn(q, str(self.out[-1]))

    def test_empty_answers(self):
        self.call()
        for _ in range(4):
            self.reply({})
        self.assertEqual(self.result()["state"], "incomplete")

    def test_cancelled_requests_and_stale_ids(self):
        self.call()
        old = self.s.form
        self.call(ident=4)
        self.assertEqual(self.result()["state"], "busy")
        self.send("notifications/cancelled", None, {"requestId": 2})
        self.assertIsNone(self.s.form)
        self.call(ident=7)
        self.reply({"q01": "Blue", "q02": "ok"}, form=old)
        self.assertEqual(self.out[-1]["method"], "elicitation/create")
        self.send("ping", 3, {})
        self.assertEqual(self.out[-1]["id"], 3)

    def test_three_batches(self):
        for i in range(3):
            self.call(ident=i + 88)
            self.assertEqual(self.out[-1]["method"], "elicitation/create")
            self.reply({"q01": "Orange", "q02": "done"})
            self.assertEqual(self.out[-1]["id"], i + 88)

    def test_old_protocol(self):
        self.s = Server(self.out.append)
        self.initialize({}, "2025-06-18")
        self.call()
        self.assertNotIn("mode", self.out[-1]["params"])
        self.s = Server(self.out.append)
        self.initialize({}, "2024-11-05")
        self.call()
        self.assertEqual(self.result()["state"], "form_unavailable")


class HookEvents(Temp):
    def fire(self, event="UserPromptSubmit", prompt="", turn="t", sid="s", host="codex", **fields):
        d = dict(hook_event_name=event, prompt=prompt, session_id=sid, turn_id=turn, **fields)
        return handle(d, self.root, platform=host)

    def record(self):
        return Store("s", self.root, "hook-codex").read()

    def test_optin(self):
        for raw in ("Stop", "继续", "普通内容", "讨论 TimeStop on 指令", "TimeStop 名称"):
            self.assertIsNone(self.fire(prompt=raw))
        self.assertIsNone(self.record())
        self.assertEqual(self.fire(prompt="TimeStop status")["decision"], "block")
        self.assertIsNone(self.record())
        self.fire(prompt="TimeStop on")
        self.assertIsNone(self.fire(prompt="continue", sid="another"))
        self.assertIn("TimeStop is active", str(self.fire(prompt="next")))
        self.fire(prompt="时停中文")
        self.assertIn("保护规则", str(self.fire(prompt="时停状态")))
        self.fire(prompt="关闭时停")
        self.assertIsNone(self.record())

    def test_partial(self):
        self.fire(prompt="开启时停 文字")
        self.fire(prompt="先问我")
        self.assertFalse(
            self.fire("Stop", last_assistant_message="【时停待答 2】\n1. 格式\n2. 标题")["continue"]
        )
        for raw in ("1. A", "继续", "1. a\n2.  ", "2. a\n1. b", "1. a\n1. b"):
            self.assertEqual(self.fire(prompt=raw)["decision"], "block")
        self.fire(prompt="暂停")
        self.assertEqual(self.fire(prompt="1. A\n2. B")["decision"], "block")
        self.assertIn("2 道题", str(self.fire(prompt="继续：1. A\n2. B")))
        self.assertEqual(self.record()["pending"], 0)

    def test_same_turn_while_asking(self):
        self.fire(prompt="TimeStop on")
        self.fire(prompt="go")
        item = {
            "tool_name": "mcp__timestop_native__timestop_ask_all",
            "tool_input": {"questions": BATCH},
            "tool_use_id": "one",
        }
        self.fire("PreToolUse", **item)
        self.fire("PreModelRequest")
        self.assertEqual(self.record()["during"], 1)
        self.assertIn("got through", str(self.fire(prompt="TimeStop status")))
        self.assertEqual(self.fire(prompt="Resume")["decision"], "block")
        self.fire("PostToolUse", tool_response={}, **{**item, "tool_use_id": "two"})
        self.assertTrue(self.record()["form"])
        self.fire("Interrupt")
        self.assertTrue(self.record()["manual"])
        self.assertIn("Re-ask", str(self.fire(prompt="Resume")))

    def test_lost_form_recovery(self):
        item = dict(tool_name="timestop_ask_all", tool_input={"questions": BATCH}, tool_use_id="1")
        self.fire("PreToolUse", **item)
        self.assertEqual(self.fire(prompt="Resume")["decision"], "block")
        self.assertIn("Still paused", str(self.fire(prompt="TimeStop recover form")))
        self.fire("PostToolUse", tool_response={}, **item)
        self.assertEqual(self.fire(prompt="do more")["decision"], "block")
        self.assertIn("Re-ask", str(self.fire(prompt="Resume")))
        self.assertFalse(self.record()["manual"])

    def test_only_async_questions(self):
        self.fire(prompt="开启时停")
        for tool in ASYNC_NAMES:
            res = self.fire("PreToolUse", tool_name=tool, tool_input={"questions": ["test"]})
            self.assertEqual(res["hookSpecificOutput"]["permissionDecision"], "deny")
        for name in (
            "Bash",
            "request_permissions",
            "approve",
            "request_user_input",
            "mcp__unrelated__request_user_input_async",
        ):
            self.assertIsNone(self.fire("PreToolUse", tool_name=name))
        self.assertEqual(self.record()["redirects"], len(ASYNC_NAMES))

    def test_stale_limit(self):
        self.fire(prompt="开启时停")
        self.fire(prompt="第一回", turn="T1")
        self.fire(prompt="下一回", turn="T2")
        self.fire("PostModelRequest", turn="T1", status="failed", error="usage_limit_reached")
        self.assertFalse(self.record()["limit"])
        for err in ("429", "rate limit", "unrelated error"):
            self.fire("PostModelRequest", turn="T2", status="failed", error=err)
            self.assertFalse(self.record()["limit"])
        self.fire(
            "PostModelRequest", turn="T2", status="failed", error={"type": "usageLimitExceeded"}
        )
        self.assertTrue(self.record()["limit"])
        self.assertEqual(self.fire(prompt="误发")["decision"], "block")

    def test_multiple_agents(self):
        self.fire(prompt="TimeStop on", host="claude")
        self.assertIn("unavailable", str(self.fire(prompt="TimeStop status", host="claude")))
        self.fire(
            "Stop", host="claude", last_assistant_message="[[TIMESTOP WAIT 3]]\n1. A\n2. B\n3. C"
        )
        self.assertIsNone(self.record())
        self.assertEqual(self.fire(prompt="1. A\n2. B", host="claude")["decision"], "block")
        self.assertIn("3 answers", str(self.fire(prompt="1. A\n2. B\n3. C", host="claude")))

    def test_namespace(self):
        for tool in ASK_NAMES:
            self.fire(
                "PreToolUse", tool_name=tool, tool_use_id="n", tool_input={"questions": BATCH}
            )
            self.assertTrue(self.record()["form"])
            self.fire(prompt="TimeStop off")
            self.assertIsNone(self.record())

    def test_no_private_input(self):
        self.fire(prompt="TimeStop on")
        self.fire(prompt="private-user-marker")
        self.fire(
            "PreToolUse",
            tool_name="timestop_ask_all",
            tool_use_id="private-tool-marker",
            tool_input={"questions": ["private-question-marker"]},
        )
        self.fire(
            "PostToolUse",
            tool_name="timestop_ask_all",
            tool_use_id="private-tool-marker",
            tool_response={
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(
                            {
                                "state": "answered",
                                "responses": [{"answer": "private-answer-marker"}],
                            }
                        ),
                    }
                ]
            },
        )
        for file in self.root.iterdir():
            if file.is_file():
                self.assertNotIn(b"private-", file.read_bytes())

    def test_corrupt_profile(self):
        self.fire(prompt="开启时停")
        self.g.store.path.write_bytes(b"not a database")
        self.assertEqual(self.fire(prompt="test")["decision"], "block")

    def test_manifest_language(self):
        for lang in ("en", "zh-CN"):
            for host in ("codex", "claude"):
                folder = build(self.root / host / lang, lang, host)
                form = json.loads((folder / ".mcp.json").read_text(encoding="utf-8"))
                args = form["mcpServers"]["timestop-native"]["args"]
                self.assertEqual("--zh" in args, lang == "zh-CN")
                self.assertTrue((folder / "skills/timestop/SKILL.md").is_file())
                skill_text = (folder / "skills/timestop/SKILL.md").read_text(encoding="utf-8")
                self.assertEqual("## 开始工作前" in skill_text, lang == "zh-CN")
                if host == "codex":
                    label = (folder / "skills/timestop/agents/openai.yaml").read_text(
                        encoding="utf-8"
                    )
                    self.assertEqual("TimeStop 时停" in label, lang == "zh-CN")
                cfg = json.loads((folder / "hooks/hooks.json").read_text(encoding="utf-8"))
                self.assertEqual(len(cfg["hooks"]), 8 if host == "codex" else 5)
                self.assertIn("PostToolUse", cfg["hooks"])
                with self.assertRaises(FileExistsError):
                    build(self.root / host / lang, lang, host)


class Audit(unittest.TestCase):
    def synthetic(self):
        rows = []

        def add(ms, category, **p):
            rows.append(
                json.dumps(
                    dict(timestamp=f"2026-01-01T00:00:{ms:02d}.000Z", type=category, payload=p)
                )
            )

        def record(t, key, n):
            add(
                t,
                "token_usage_record",
                turn_id="main",
                response_id=key,
                usage={
                    "input_tokens": 44,
                    "cached_input_tokens": 40,
                    "output_tokens": n,
                    "reasoning_output_tokens": n // 2,
                },
            )

        add(0, "event_msg", type="task_started", turn_id="main")
        add(1, "response_item", type="custom_tool_call", name="exec", input="timestop_ask_all")
        record(2, "call", 6)
        add(
            11,
            "event_msg",
            type="item_completed",
            item=dict(type="McpToolCall", tool="timestop_ask_all", duration=dict(secs=10, nanos=0)),
        )
        add(
            12,
            "response_item",
            type="function_call",
            name="request_user_input_async",
            call_id="private-call-id",
        )
        record(13, "initial", 18)
        add(14, "response_item", type="function_call_output", call_id="private-call-id")
        record(15, "response-2", 24)
        record(16, "response-2", 24)
        add(17, "event_msg", type="item_completed", item={"type": "CommandExecution"})
        add(
            18,
            "token_usage_record",
            turn_id="other",
            response_id="other",
            usage={"output_tokens": 99},
        )
        record(19, "response-3", 30)
        add(
            20,
            "response_item",
            type="message",
            role="user",
            content="request_user_input_async private-call-id private text",
        )
        return rows

    def test_distinct_and_boundary(self):
        d = analyze(self.synthetic())
        f, a = d["windows"]
        self.assertEqual((f["matched_usage_records"], f["dispatch_boundary_records"]), (0, 1))
        self.assertEqual(
            (a["matched_usage_records"], a["output_tokens"], a["reasoning_within_output"]),
            (2, 54, 27),
        )
        self.assertEqual(a["tool_events"], {"CommandExecution": 1})
        self.assertNotIn("private", str(d))

    def test_cutoff(self):
        a = analyze(self.synthetic(), stamp("2026-01-01T00:00:12Z"), stamp("2026-01-01T00:00:18Z"))[
            "windows"
        ][0]
        self.assertEqual(a["output_tokens"], 24)
        self.assertFalse(a["reply_seen"])

    def test_invalid_duration(self):
        rows = [x.replace('"nanos": 0', '"nanos": "invalid"') for x in self.synthetic()]
        d = analyze(rows)
        self.assertEqual(d["malformed_lines"], 1)
        self.assertEqual(len(d["windows"]), 1)

    def test_missing_details_are_unknown(self):
        rows = []
        for line in self.synthetic():
            payload = json.loads(line)
            if payload.get("type") == "token_usage_record":
                payload["payload"]["usage"].pop("reasoning_output_tokens", None)
            rows.append(json.dumps(payload))
        a = analyze(rows)["windows"][1]
        self.assertEqual(a["output_tokens"], 54)
        self.assertIsNone(a["reasoning_within_output"])

    def test_truncated_wait(self):
        w = analyze(self.synthetic(), until=stamp("2026-01-01T00:00:05Z"))["windows"][0]
        self.assertEqual(w["observed"], "unknown")
        self.assertIsNone(w["output_tokens"])

    def test_no_evidence(self):
        rows = [x for x in self.synthetic() if "token_usage_record" not in x]
        d = analyze(rows + ["bad line"])
        self.assertEqual(d["malformed_lines"], 1)
        for v in d["windows"]:
            self.assertEqual(v["observed"], "unknown")
            self.assertIsNone(v["output_tokens"])


if __name__ == "__main__":
    unittest.main()
