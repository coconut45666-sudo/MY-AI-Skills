"""Synchronous MCP stdio server. It cannot contact a provider or read a transcript."""

import json
import sys
import uuid

from questions import (
    VERSION,
    Sensitive,
    encode,
    fallback,
    language,
    parse_batch,
    select,
)

TOOL = "timestop_ask_all"
PROTO = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def tool_spec(lang):
    description = select(
        lang,
        "When TimeStop is requested, ask ALL non-sensitive questions in one blocking form. Preserve choices using options. Call alone, wait for state=answered. On failure or cancel, finish the turn with the returned questions. Repeat this policy for later questions. Never poll, use asynchronous prompts or run concurrent work.",
        "用户启用时停后，一次用同步表单问完本组普通问题。选择题必须传 options。单独调用，只有 state=answered 才继续。失败或取消时，把返回的问题作为最终回复并结束本轮。后续提问沿用此规则。不得轮询、使用异步提问或同时继续工作。",
    )
    text = {"type": "string", "minLength": 1, "maxLength": 300}
    entry = {
        "type": "object",
        "required": ["text"],
        "additionalProperties": False,
        "properties": {
            "text": text,
            "options": {
                "type": "array",
                "maxItems": 12,
                "description": select(
                    lang,
                    "Use 2 to 12 choices. Omit for free text.",
                    "选择题给出 2 到 12 项。开放题省略此字段。",
                ),
                "items": {"type": "string", "minLength": 1, "maxLength": 120},
            },
        },
    }
    return {
        "name": TOOL,
        "title": select(lang, "TimeStop · Answer together", "TimeStop · 一次答完"),
        "description": description,
        "inputSchema": {
            "type": "object",
            "required": ["questions"],
            "additionalProperties": False,
            "properties": {
                "questions": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 12,
                    "items": {"anyOf": [entry, text]},
                },
                "language": {"type": "string", "enum": ["en", "zh-CN"]},
            },
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    }


class Server:
    def __init__(self, send, lang="en"):
        self.send = send
        self.default = lang
        self.ready = False
        self.version = None
        self.supports_form = False
        self.clear()

    def clear(self):
        self.call = None
        self.form = None
        self.batch = []
        self.answers = {}
        self.lang = self.default
        self.attempt = 0

    def reply(self, ident, payload):
        self.send({"jsonrpc": "2.0", "id": ident, "result": payload})

    def error(self, ident, code, detail):
        self.send({"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": detail}})

    def tool_result(self, ident, body):
        self.reply(ident, {"content": [{"type": "text", "text": encode(body)}], "isError": False})

    def finish(self, state):
        body = {"state": state}
        if state == "answered" and len(self.answers) == len(self.batch) and self.batch:
            body["responses"] = [
                {"question": q.text, "answer": self.answers[i]} for i, q in enumerate(self.batch, 1)
            ]
            body["note"] = select(
                self.lang,
                "Use the answers only for these questions. For EVERY later clarification in this conversation, call timestop_ask_all alone again with options or end the turn. Do not switch to an asynchronous prompt. This result does not verify a host-wide lock.",
                "回答只适用于对应问题。本对话后续每次澄清都要再次单独调用 timestop_ask_all，并保留选项，或直接列题结束本轮。不要切回异步提问。此结果不能证明宿主已全局锁定。",
            )
        else:
            body["state"] = state if state != "answered" else "incomplete"
            body["note"] = select(
                self.lang,
                "The batch is incomplete. Use final_message as your final response and stop. Do not retry, poll or perform work.",
                "这组问题尚未答全。用 final_message 作为最终答复并结束本轮，不要重试、轮询或继续工作。",
            )
            body["final_message"] = fallback(self.batch, self.lang)
        ident = self.call
        self.clear()
        self.tool_result(ident, body)

    def elicit(self):
        self.attempt += 1
        self.form = "ts-" + uuid.uuid4().hex
        fields = {
            f"q{i:02d}": q.field(i) for i, q in enumerate(self.batch, 1) if i not in self.answers
        }
        n = len(fields)
        msg = select(
            self.lang,
            f"TimeStop · {n} required. Submit all answers to continue. Do not enter credentials.",
            f"TimeStop · 还需填写 {n} 项。全部提交后继续。请勿填写密码或验证码。",
        )
        params = {
            "message": msg,
            "requestedSchema": {"type": "object", "properties": fields, "required": list(fields)},
        }
        if self.version >= "2025-11-25":
            params["mode"] = "form"
        self.send(
            {"jsonrpc": "2.0", "id": self.form, "method": "elicitation/create", "params": params}
        )

    def receive(self, msg):
        if self.call is None or not self.form or msg.get("id") != self.form:
            return
        result = msg.get("result")
        if "error" in msg or not isinstance(result, dict):
            self.finish("form_unavailable")
            return
        if result.get("action") != "accept":
            self.finish("cancelled")
            return
        answers = result.get("content")
        if not isinstance(answers, dict):
            answers = {}
        for i, q in enumerate(self.batch, 1):
            val = answers.get(f"q{i:02d}")
            if i not in self.answers and q.accepts(val):
                self.answers[i] = val.strip()
        if len(self.answers) == len(self.batch):
            self.finish("answered")
        elif self.attempt >= max(4, len(self.batch) + 1):
            self.finish("incomplete")
        else:
            # Re-ask only missing entries, without releasing the model.
            self.elicit()

    def ask(self, ident, params):
        if params.get("name") != TOOL:
            return self.error(ident, -32602, "Unknown tool")
        if self.call is not None:
            return self.tool_result(
                ident,
                {
                    "state": "busy",
                    "note": select(
                        self.lang,
                        "An earlier form is still open. Stop other work.",
                        "前一个表单仍未提交，请停止其他工作。",
                    ),
                },
            )
        args = params.get("arguments")
        if not isinstance(args, dict) or set(args) - {"questions", "language"}:
            return self.error(ident, -32602, "Invalid arguments")
        lang = language(args.get("language"), args.get("questions"), self.default)
        try:
            batch = parse_batch(args.get("questions"))
        except Sensitive:
            return self.tool_result(
                ident,
                {
                    "state": "sensitive",
                    "note": select(
                        lang,
                        "Do not ask for secrets. Use official authorization and stop here.",
                        "不要索取秘密。请引导用户使用官方授权界面并结束本轮。",
                    ),
                },
            )
        except ValueError:
            return self.tool_result(
                ident,
                {
                    "state": "invalid",
                    "note": select(
                        lang,
                        "Finish with a numbered list of non-sensitive questions. Do not proceed.",
                        "将普通问题编号列出并结束本轮，不要继续。",
                    ),
                },
            )
        self.call = ident
        self.batch = batch
        self.lang = lang
        if self.supports_form:
            self.elicit()
        else:
            self.finish("form_unavailable")

    def handle(self, msg):
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            return
        m = msg.get("method")
        if not m:
            return self.receive(msg)
        params = msg.get("params", {})
        if not isinstance(params, dict):
            return
        if m == "notifications/cancelled":
            token = params.get("requestId")
            if self.call is not None and type(token) is type(self.call) and token == self.call:
                self.clear()
            return
        ident = msg.get("id")
        if type(ident) not in (str, int):
            return
        if m == "ping":
            return self.reply(ident, {})
        if m == "initialize":
            if self.ready:
                return self.error(ident, -32600, "Already initialized")
            version = params.get("protocolVersion")
            self.version = version if version in PROTO else PROTO[0]
            caps = params.get("capabilities")
            forms = caps.get("elicitation") if isinstance(caps, dict) else None
            self.supports_form = (
                self.version >= "2025-06-18"
                and isinstance(forms, dict)
                and (not forms or isinstance(forms.get("form"), dict))
            )
            self.ready = True
            return self.reply(
                ident,
                {
                    "protocolVersion": self.version,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "timestop-native", "version": VERSION},
                },
            )
        if not self.ready:
            return self.error(ident, -32002, "Initialize first")
        if m == "tools/list":
            return self.reply(ident, {"tools": [tool_spec(self.default)]})
        if m == "tools/call":
            return self.ask(ident, params)
        if m in ("resources/list", "resources/templates/list", "prompts/list"):
            return self.reply(
                ident,
                {
                    "resources/list": {"resources": []},
                    "resources/templates/list": {"resourceTemplates": []},
                    "prompts/list": {"prompts": []},
                }[m],
            )
        self.error(ident, -32601, "Method not found")


def main():
    def write(value):
        sys.stdout.buffer.write(encode(value).encode("utf-8") + b"\n")
        sys.stdout.buffer.flush()

    server = Server(write, "zh-CN" if "--zh" in sys.argv else "en")
    try:
        while True:
            data = sys.stdin.buffer.readline(1048577)
            if not data or len(data) > 1048576:
                return
            try:
                server.handle(json.loads(data))
            except (ValueError, UnicodeError, RecursionError):
                server.error(None, -32700, "Invalid JSON")
    except BrokenPipeError:
        pass


if __name__ == "__main__":
    main()
