"""Opt-in local hooks. Admission for native prompts, observation for model attempts."""

import json
import os
import re
import sqlite3
import sys
from pathlib import Path

from questions import VERSION, encode, language, parse_batch, select
from storage import Store, digest

ASK_NAMES = {
    "mcp__plugin_timestop-native_timestop-native__timestop_ask_all",
    "mcp__plugin_timestop_native_timestop_native__timestop_ask_all",
    "mcp__timestop_native__timestop_ask_all",
    "mcp__timestop-native__timestop_ask_all",
    "mcp__timestop__timestop_ask_all",
    "timestop_ask_all",
}
ASYNC_NAMES = {
    "request_user_input_async",
    "functions.request_user_input_async",
    "message_user__request_user_input_async",
    "mcp__message_user__request_user_input_async",
    "message_user.request_user_input_async",
}
EVENTS = {
    "SessionStart",
    "UserPromptSubmit",
    "PreToolUse",
    "PostToolUse",
    "PreModelRequest",
    "PostModelRequest",
    "Stop",
    "Interrupt",
}
COMMANDS = {
    "on": (
        "开启时停",
        "启动时停",
        "启用时停",
        "时停开启",
        "时停",
        "timestop on",
        "time stop on",
        "enable timestop",
    ),
    "on_text": ("开启时停 文字", "时停开启 文字", "timestop on text"),
    "on_forms": ("开启时停 弹窗", "timestop on forms"),
    "off": ("关闭时停", "停用时停", "timestop off", "disable timestop"),
    "status": ("时停状态", "timestop status"),
    "pause": ("时停暂停", "timestop pause"),
    "recover": ("时停找回表单", "timestop recover form"),
    "resume": ("时停继续", "时停恢复", "timestop resume"),
    "text": ("时停文字", "timestop text"),
    "forms": ("时停弹窗", "timestop forms"),
    "zh-CN": ("时停中文", "timestop zh"),
    "en": ("时停英文", "timestop en"),
}
CMD = {value: k for k, values in COMMANDS.items() for value in values}
ON = {"on", "on_text", "on_forms"}
RESUME = re.compile(
    r"^(?:继续|时停继续|时停恢复|(?:timestop\s+)?resume)\s*[:：]\s*(.+)$", re.I | re.S
)
LIMIT = re.compile(
    r"usage[ _-]?limit[ _-]?(?:exceeded|reached)|(?:hit|reached) (?:your |the )?usage limit|insufficient[ _-]?quota|quota[ _-]?(?:exceeded|exhausted)|weekly limit reached|已(?:达到|用完).{0,8}(?:用量上限|额度)|额度已用尽",
    re.I,
)
TAG = re.compile(
    r"^(?:\*\*)?(?:【时停待答\s*(\d{1,2})】|\[\[TIMESTOP WAIT (\d{1,2})\]\])(?:\*\*)?(?:\s|$)", re.I
)


def block(reason):
    return {"decision": "block", "reason": "TimeStop · " + reason}


def note(event, body):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": body}}


def denied(reason):
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "TimeStop · " + reason,
        }
    }


def text(s, en, zh):
    return select(s.get("lang"), en, zh)


def rules(s, resume=False, n=0):
    intro = text(s, "TimeStop is active in this local chat. ", "TimeStop 已在本对话开启。")
    if resume:
        intro += text(
            s,
            "Resume from the last verified result. Check side effects before repeating any action. ",
            "从上一个已确认结果继续。先核对文件和外部操作，不要重复执行。",
        )
    if s.pop("repeat", False):
        intro += text(
            s,
            "The last form was interrupted. Re-ask that group before dependent work. ",
            "上一组表单在中途停止。请先重新询问该组，再处理相关工作。",
        )
    if n:
        intro += text(s, f"The user submitted all {n} answers. ", f"本次已提交 {n} 道题的回答。")
    if not s.get("textOnly"):
        intro += text(
            s,
            'For every clarification, call timestop_ask_all alone with questions such as [{"text":"Format?","options":["PDF","HTML"]},{"text":"Title?"}]. Preserve choices. Wait for state=answered. If cancelled, timed out or unavailable, use text below and end the turn. ',
            '每次提问都单独同步调用 timestop_ask_all。questions 示例为 [{"text":"格式？","options":["PDF","HTML"]},{"text":"标题？"}]。选择题保留 options。只在 state=answered 后继续。取消、超时或不可用时，改用下述文字方式并结束本轮。',
        )
    return intro + text(
        s,
        "For a text question, finish the turn. Start the final message with [[TIMESTOP WAIT N]] where N is the count from 1 to 12. Number the questions including choices. Ask for one numbered reply per line in a single message. No asynchronous questions, work in parallel, waiting loops, timers, secrets or approval substitutes. Never claim billing has stopped.",
        "文字提问直接用最终回复并结束本轮。首行严格写【时停待答 N】，N 换成实际题数 1 至 12。按题号列出全部问题和选项，请用户在同一条消息里逐行编号答完。不要切到异步提问、并行工作、轮询、催答或自行续跑。禁止索取秘密、替代权限审批或承诺零计费。",
    )


def held(s):
    return any(s.get(x) for x in ("manual", "pending", "limit", "form"))


def how(s):
    manual = s.get("manual") or s.get("limit")
    msg = text(s, "After the quota resets, ", "额度恢复后，") if s.get("limit") else ""
    if s.get("form"):
        return text(
            s,
            "Submit the open form. If it is gone, stop the turn first. Only after it has stopped, send TimeStop recover form.",
            "请提交已打开的表单。若表单已消失，请先停止这一轮。确认停止后可发送「时停找回表单」。",
        )
    if s.get("pending"):
        n = s["pending"]
        prefix = text(s, 'start with "Resume: " and ', "用「继续：」开头，") if manual else ""
        return (
            msg
            + prefix
            + text(
                s,
                f"send all {n} numbered answers, one per line in one message.",
                f"请在同一条消息中按题号逐行答完 {n} 题。",
            )
        )
    if manual:
        return msg + text(
            s,
            'send "Resume" or "Resume: details" here.',
            "在原对话发「继续」或「继续：补充说明」。",
        )
    return text(
        s,
        'Use the native Stop button to interrupt. Send "TimeStop status" to check.',
        "运行中请点原生停止按钮，发送「时停状态」可以检查。",
    )


def status(s):
    flags = []
    for key, en, zh in (
        ("manual", "input locked", "已锁住后续输入"),
        ("limit", "quota exhausted", "额度限制"),
        ("pending", "waiting for answers", "等待完整答复"),
        ("form", "form pending", "表单等待中"),
    ):
        if s.get(key):
            flags.append(text(s, en, zh))
    if not flags:
        flags.append(text(s, "rules active", "保护规则已启用"))
    seen = s.get("seen", 0)
    during = s.get("during", 0)
    forms = s.get("forms", 0)
    redirects = s.get("redirects", 0)
    mode = text(s, "text", "文字") if s.get("textOnly") else text(s, "form first", "优先表单")
    counters = text(
        s,
        f"Local hooks observed {seen} model starts, {during} while on hold, {forms} forms and {redirects} redirected async prompts. Not billing data.",
        f"本地钩子观察到 {seen} 次模型请求开始，等待期间 {during} 次。表单 {forms} 次，拦截异步提问 {redirects} 次。此记录不能核对账单。",
    )
    if during:
        counters += text(
            s,
            " A request got through during a hold. Stop the active turn and check other tools.",
            " 检测到等待期间仍有新请求。请停止当前轮次并检查其他工具。",
        )
    if s.get("platform") == "claude":
        counters = text(
            s,
            f"Forms observed: {forms}. Model and quota events are unavailable on this adapter.",
            f"观察到 {forms} 次表单。此适配器无法统计模型请求或自动识别额度事件。",
        )
    return " · ".join([VERSION] + flags + [mode]) + "\n" + counters + "\n" + how(s)


def complete(ans, n):
    if not ans.strip():
        return False
    if n == 1:
        return not re.fullmatch(r"[（(]?1[.．、:：)）]\s*", ans.strip())
    lines = [line.strip() for line in ans.splitlines() if line.strip()]
    return len(lines) == n and all(
        re.fullmatch(rf"(?:[（(]?{i}[.．、:：)）]|第{i}题[:：])\s*\S.*", line)
        for i, line in enumerate(lines, 1)
    )


def handle_prompt(s, raw, turn, cmd, explicit):
    if cmd == "off":
        msg = text(
            s,
            "Off for this conversation. Local marker removed.",
            "此对话已关闭时停，已清除本地标记。",
        )
        s.clear()
        return block(msg)
    if cmd == "status":
        return block(status(s))
    if cmd == "recover":
        if not s.get("form"):
            return block(text(s, "No open form on record. ", "没有未关闭的表单记录。") + how(s))
        s.update(form=None, repeat=True, manual=True)
        s.pop("formCount", None)
        return block(
            text(
                s, "Lost form marked for re-asking. Still paused. ", "已标记重新提问，当前仍暂停。"
            )
            + how(s)
        )
    if cmd in ("en", "zh-CN"):
        s["lang"] = cmd
        return block(text(s, "Language changed to English.", "已切换到中文。"))
    if cmd in ON or cmd in {"forms", "text"}:
        if cmd != "on":
            s["textOnly"] = cmd in ("text", "on_text")
        return block(
            text(s, "Enabled for this conversation. ", "此对话已开启。")
            + text(s, "Text questions. ", "文字提问。") * int(bool(s.get("textOnly")))
            + how(s)
        )
    if cmd == "pause" or raw.casefold() in ("暂停", "pause"):
        s["manual"] = True
        return block(
            text(
                s,
                "Later input is locked. Use the host Stop button to stop a running turn. ",
                "后续输入已锁住。若仍在工作，请点原生停止按钮。",
            )
            + how(s)
        )
    bare = cmd == "resume" or raw.casefold() in {
        "继续",
        "恢复",
        "继续任务",
        "继续工作",
        "resume",
        "continue",
    }
    pref = RESUME.fullmatch(raw)
    resume = bare or bool(pref and pref[1].strip())
    if s.get("form"):
        return block(how(s))
    if (s.get("manual") or s.get("limit")) and not resume:
        return block(
            text(s, "Still paused. Input withheld. ", "仍在等待，消息没有交给模型。") + how(s)
        )
    n = s.get("pending", 0)
    if n and (bare or not complete(pref[1].strip() if pref else raw, n)):
        return block(
            text(
                s,
                "Incomplete. Resend the whole numbered group. Drafts are not kept. ",
                "尚未答全。未保存草稿，请重新提交整组答案。",
            )
            + how(s)
        )
    previously = held(s)
    s.update(activeTurn=turn, manual=False, limit=False, pending=0)
    return note("UserPromptSubmit", rules(s, resume or previously, n))


def answer_result(payload):
    if not isinstance(payload, dict) or payload.get("isError"):
        return None
    data = payload.get("content", [])
    if not isinstance(data, list):
        return None
    for row in data:
        if not isinstance(row, dict) or row.get("type") != "text":
            continue
        try:
            item = json.loads(row.get("text", ""))
        except (ValueError, TypeError):
            continue
        if isinstance(item, dict):
            return item
    return None


def apply(s, data, event, tool, raw, cmd, explicit):
    turn = str(data.get("turn_id") or "")[:160]
    old = bool(turn and s.get("activeTurn") and turn != s.get("activeTurn"))
    if event == "UserPromptSubmit":
        return handle_prompt(s, raw, turn, cmd, explicit)
    if event == "SessionStart":
        return note(event, rules(dict(s))) if not held(s) else None
    if event == "Interrupt":
        if s.get("form"):
            s["repeat"] = True
        s.update(manual=True, form=None, interrupted=s.get("interrupted", 0) + 1)
        return {
            "systemMessage": "TimeStop · "
            + text(s, "Native stop recorded. ", "已记录原生停止。")
            + how(s)
        }
    if event == "PreModelRequest":
        s["seen"] = s.get("seen", 0) + 1
        if held(s):
            s["during"] = s.get("during", 0) + 1
        return None
    if event == "PostModelRequest":
        if (
            not old
            and data.get("status") == "failed"
            and LIMIT.search(str(data.get("error", ""))[:16000])
        ):
            s["limit"] = True
        return None
    if event == "Stop":
        if old:
            return None
        tag = TAG.match(str(data.get("last_assistant_message") or "").lstrip()[:64])
        if tag:
            count = int(tag[1] or tag[2])
            if 1 <= count <= 12:
                s["pending"] = count
        if s.get("form"):
            s.update(form=None, repeat=True, manual=True)
        if held(s):
            # Stop "block" means continue in Codex. It must never be used here.
            return {"continue": False, "stopReason": "TimeStop · " + how(s)}
        return None
    if event == "PreToolUse":
        if tool in ASYNC_NAMES:
            s["redirects"] = s.get("redirects", 0) + 1
            return denied(
                text(
                    s,
                    "This chat requested blocking questions. Use timestop_ask_all alone or end with [[TIMESTOP WAIT N]] and numbered choices.",
                    "已启用同步提问。请单独使用 timestop_ask_all 保留选项，或按【时停待答 N】列题后结束本轮。",
                )
            )
        if tool not in ASK_NAMES:
            return None
        if held(s):
            return denied(how(s))
        if s.get("textOnly"):
            return denied(
                text(
                    s,
                    "Use [[TIMESTOP WAIT N]] numbered text and finish.",
                    "请用【时停待答 N】编号列题并结束本轮。",
                )
            )
        args = data.get("tool_input") or {}
        try:
            batch = parse_batch(args.get("questions"))
        except (ValueError, AttributeError):
            return None
        key = digest(str(data.get("tool_use_id", "")))
        s.update(activeTurn=turn, form=key, forms=s.get("forms", 0) + 1, formCount=len(batch))
        return None
    if event == "PostToolUse" and tool in ASK_NAMES:
        if not s.get("form") or s["form"] != digest(str(data.get("tool_use_id", ""))):
            return None
        s["form"] = None
        result = answer_result(data.get("tool_response")) or {}
        n = s.pop("formCount", 0)
        rows = result.get("responses")
        if (
            result.get("state") == "answered"
            and isinstance(rows, list)
            and n == len(rows)
            and all(
                isinstance(r, dict) and isinstance(r.get("answer"), str) and r["answer"].strip()
                for r in rows
            )
        ):
            return note(
                event,
                text(
                    s,
                    "Retain TimeStop for every later question. Use the same blocking form with options or finish the turn.",
                    "同一对话的后续问题继续沿用 TimeStop 同步表单，保留选项，或列题后结束本轮。",
                ),
            )
        s["pending"] = n
        return note(
            event,
            text(
                s,
                "Incomplete answers. Finish this turn with numbered questions; no further work.",
                "尚未收到完整答复。请列出编号问题并结束本轮，停止其他工作。",
            ),
        )
    return None


def handle(data, root, default="en", platform="codex"):
    if not isinstance(data, dict):
        return None
    event = data.get("hook_event_name")
    sid = data.get("session_id")
    if event not in EVENTS or not isinstance(sid, str) or not sid.strip() or data.get("agent_type"):
        return None
    raw = str(data.get("prompt") or "").strip() if event == "UserPromptSubmit" else ""
    cmd = CMD.get(raw.casefold())
    tool = data.get("tool_name", "")
    if not isinstance(tool, str):
        return None
    args = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    explicit = bool(re.match(r"^\$timestop(?:-native)?(?:\s|$)", raw, re.I))
    arming = cmd in ON or explicit or (event == "PreToolUse" and tool in ASK_NAMES)
    if event in ("PreToolUse", "PostToolUse") and tool not in ASK_NAMES | ASYNC_NAMES:
        return None
    lang = language(args.get("language"), raw or args.get("questions"), default)
    if raw.lower().startswith(("timestop ", "enable timestop", "disable timestop")):
        lang = "en"
    db = Store(sid, root, "hook-" + platform)
    try:
        with db.edit(arming) as s:
            if s is None:
                if cmd:
                    return block(
                        select(
                            lang,
                            'Off for this conversation. Send "TimeStop on" first.',
                            "本对话尚未启用，请先单独发送「开启时停」。",
                        )
                    )
                return None
            if not s:
                s.update(
                    lang=lang,
                    seen=0,
                    forms=0,
                    during=0,
                    manual=False,
                    limit=False,
                    pending=0,
                    textOnly=False,
                    interrupted=0,
                    activeTurn="",
                )
            s["platform"] = platform
            if cmd in ON:
                s["lang"] = lang
            return apply(s, data, event, tool, raw, cmd, explicit)
    except (OSError, sqlite3.Error, TypeError, ValueError, KeyError):
        msg = select(
            lang,
            "Cannot read local state. Check the plugin storage or disable this hook.",
            "无法核实本地标记，请检查插件目录或在宿主设置中停用此钩子。",
        )
        if event == "UserPromptSubmit":
            return block(msg)
        if event == "PreToolUse":
            return denied(msg)
        return {"systemMessage": "TimeStop · " + msg} if event == "Interrupt" else None


def main():
    if hasattr(os, "umask"):
        os.umask(0o077)
    buf = sys.stdin.buffer.read(8 * 1024 * 1024 + 1)
    if not buf or len(buf) > 8 * 1024 * 1024:
        return
    try:
        doc = json.loads(buf)
    except (ValueError, RecursionError):
        return
    host = "claude" if "--claude" in sys.argv else "codex"
    base = os.environ.get("CLAUDE_PLUGIN_DATA" if host == "claude" else "PLUGIN_DATA")
    if not base or not Path(base).is_absolute():
        from storage import base_dir

        base = base_dir() / "hooks" / host
    result = handle(doc, base, "zh-CN" if "--zh" in sys.argv else "en", host)
    if result:
        sys.stdout.buffer.write((encode(result) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
