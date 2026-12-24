"""A portable question batch for the synchronous MCP tool and the host gate."""

import json
import re
from dataclasses import dataclass

VERSION = "2.0.0"
CJK = re.compile(r"[\u3400-\u9fff]")
SECRET = re.compile(
    r"密码|口令|令牌|验证码|卡号|私钥|密钥|助记词|password|passphrase|one[ -]?time[ -]?(code|pin)|private[ _-]?key|api[ _-]?key|secret[ _-]?key|access[ _-]?token|credit[ _-]?card|seed phrase|\botp\b",
    re.I,
)


def select(lang, en, zh):
    return zh if lang == "zh-CN" else en


def language(value, text="", default="en"):
    if str(value).lower() in ("zh", "zh-cn", "zh-hans", "zh_cn"):
        return "zh-CN"
    if str(value).lower() in ("en", "en-us", "en-gb"):
        return "en"
    return "zh-CN" if CJK.search(str(text)) else default


class Sensitive(ValueError):
    pass


def clean(text, size):
    if (
        not isinstance(text, str)
        or not text.strip()
        or len(text) > size
        or re.search(r"[\x00-\x1f\x7f]", text)
    ):
        raise ValueError("invalid field")
    if SECRET.search(text):
        raise Sensitive("credentials or secrets")
    return text.strip()


@dataclass(frozen=True)
class Question:
    text: str
    options: tuple = ()

    @classmethod
    def parse(cls, obj):
        if isinstance(obj, str):
            return cls(clean(obj, 300))
        if not isinstance(obj, dict) or set(obj) - {"text", "options", "title", "question"}:
            raise ValueError("invalid question")
        title = [obj[key] for key in ("text", "question", "title") if key in obj]
        if len(title) != 1:
            raise ValueError("ambiguous question")
        options = obj.get("options", [])
        if not isinstance(options, list) or len(options) == 1 or len(options) > 12:
            raise ValueError("invalid choices")
        labels = tuple(clean(x, 120) for x in options)
        if len({x.casefold() for x in labels}) != len(labels):
            raise ValueError("duplicate choice")
        return cls(clean(title[0], 300), labels)

    def field(self, index):
        field = {"type": "string", "title": f"{index}. {self.text}"}
        if self.options:
            # Both older and newer MCP clients support this single-select enum.
            field["enum"] = list(self.options)
        else:
            field.update(minLength=1, maxLength=4096)
        return field

    def accepts(self, value):
        return (
            isinstance(value, str)
            and 0 < len(value.strip()) <= 4096
            and (not self.options or value.strip() in self.options)
        )


def parse_batch(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= 12:
        raise ValueError("batch size")
    return [Question.parse(q) for q in raw]


def fallback(questions, lang):
    mark = select(lang, f"[[TIMESTOP WAIT {len(questions)}]]", f"【时停待答 {len(questions)}】")
    lines = [mark]
    for i, q in enumerate(questions, 1):
        choices = (
            "  " + "  ".join(f"{chr(65 + n)}) {label}" for n, label in enumerate(q.options))
            if q.options
            else ""
        )
        lines.append(f"{i}. {q.text}{choices}")
    lines.append(
        select(
            lang,
            "Reply once with one numbered answer per line.",
            "请在同一条消息中按题号逐行答完。",
        )
    )
    return "\n".join(lines)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
