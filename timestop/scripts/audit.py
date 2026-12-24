"""Read a user-selected Codex JSONL locally. Emit only times, event counts and usage."""

import argparse
import collections
import datetime as dt
import json
import os
import re
import sqlite3
from pathlib import Path

from questions import select


def stamp(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()


def fmt(t):
    return t.isoformat(timespec="milliseconds")


def locate(thread, home=None):
    if not re.fullmatch(r"[0-9A-Fa-f-]{36}", thread or ""):
        raise ValueError("thread")
    home = Path(home or os.getenv("CODEX_HOME", Path.home() / ".codex")).expanduser().resolve()
    db = (home / "state_5.sqlite").as_uri() + "?mode=ro"
    conn = sqlite3.connect(db, uri=True)
    try:
        row = conn.execute("SELECT rollout_path FROM threads WHERE id=?", (thread,)).fetchone()
    finally:
        conn.close()
    if not row:
        raise ValueError("not found")
    path = Path(row[0]).resolve()
    if (home / "sessions").resolve() not in path.parents or path.suffix != ".jsonl":
        raise ValueError("not local")
    return path


def analyze(lines, since=None, until=None):
    usage = {}
    tools = []
    questions = []
    active = {}
    sent = {}
    mcp_start = []
    current = None
    malformed = 0
    last = None
    for i, line in enumerate(lines):
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError()
            t = stamp(row["timestamp"])
            p = row.get("payload")
            if not isinstance(p, dict):
                continue
        except (
            ValueError,
            AttributeError,
            TypeError,
            KeyError,
            OSError,
            OverflowError,
            RecursionError,
        ):
            malformed += 1
            continue
        last = t
        category = row.get("type")
        kind = p.get("type")
        if category == "event_msg" and kind == "task_started":
            current = p.get("turn_id")
        if category == "token_usage_record":
            info = p.get("usage")
            if (
                not isinstance(info, dict)
                or type(info.get("output_tokens")) is not int
                or info["output_tokens"] < 0
            ):
                malformed += 1
                continue
            key = p.get("response_id") or ("record", i)
            if not isinstance(key, (tuple, str, int)):
                continue
            usage.setdefault(
                key,
                (
                    t,
                    p.get("turn_id") or current,
                    i,
                    {
                        k: info[k]
                        for k in (
                            "input_tokens",
                            "cached_input_tokens",
                            "output_tokens",
                            "reasoning_output_tokens",
                        )
                        if type(info.get(k)) is int and info[k] >= 0
                    },
                ),
            )
        if category == "response_item":
            name = str(p.get("name", ""))
            cid = p.get("call_id")
            if kind in ("function_call", "custom_tool_call"):
                if name.endswith("request_user_input_async") and isinstance(cid, str) and cid:
                    sent[cid] = (t, current, i)
                if name.endswith("timestop_ask_all") or (
                    name in ("exec", "functions.exec")
                    and "timestop_ask_all" in str(p.get("input", p.get("arguments", "")))
                ):
                    mcp_start.append((t, current, i))
            elif kind == "function_call_output" and isinstance(cid, str) and cid in sent:
                active[cid] = (t, sent[cid][1], i)
            elif kind == "message" and p.get("role") == "user" and active:
                content = str(p.get("content", ""))
                for ticket in list(active):
                    if ticket in content and "request_user_input" in content:
                        start, turn, issued = active.pop(ticket)
                        questions.append(("async", start, t, turn, issued, i, True))
        if category == "event_msg" and kind == "item_completed":
            item = p.get("item")
            if not isinstance(item, dict):
                continue
            it = item.get("type")
            if it in ("CommandExecution", "ImageView", "FileChange", "WebSearch", "McpToolCall"):
                tools.append((i, current, it, t))
            if it == "McpToolCall" and item.get("tool") == "timestop_ask_all":
                duration = item.get("duration") or {}
                if (
                    not isinstance(duration, dict)
                    or type(duration.get("secs")) is not int
                    or type(duration.get("nanos", 0)) is not int
                    or not 0 <= duration.get("nanos", 0) < 10**9
                    or not 0 <= duration["secs"] <= 31536000
                ):
                    malformed += 1
                    continue
                try:
                    elapsed = duration["secs"] + duration.get("nanos", 0) / 1e9
                    start = t - dt.timedelta(seconds=elapsed)
                except OverflowError:
                    malformed += 1
                    continue
                candidates = [
                    r
                    for r in mcp_start
                    if r[1] == current and 0 <= abs((r[0] - start).total_seconds()) <= 2
                ]
                issued = candidates[-1][2] if candidates else None
                questions.append(("form", start, t, current, issued, i, True))
    if last:
        questions.extend(
            ("async", start, last, turn, num, None, False) for start, turn, num in active.values()
        )
    results = []
    raw = list(usage.values())
    for mode, start, end, turn, issued, finished, closed in sorted(questions, key=lambda r: r[1]):
        if end < start:
            malformed += 1
            continue
        if since and start < since or until and start >= until:
            continue
        limit = min(until, end) if until else end
        # The initial model response includes the tool call. Its usage record can be
        # flushed just after dispatch. Keep that record separate, never silently drop it.
        rows = [v for v in raw if start < v[0] < limit and (turn is None or v[1] == turn)]
        boundary = []
        if mode == "form" and issued is not None and rows and rows[0][2] == issued + 1:
            boundary = rows[:1]
            rows = rows[1:]
        totals = collections.Counter()
        for _, _, _, part in rows:
            totals.update(part)
        events = collections.Counter(
            k
            for idx, tr, k, tm in tools
            if start < tm < limit and tr == turn and (finished is None or idx < finished)
        )
        evidence = any(r[1] == turn for r in raw) if turn else bool(raw)

        def total(key):
            if not evidence or any(key not in v[3] for v in rows):
                return None
            if not rows and (malformed or not closed or limit != end):
                return None
            return totals[key]

        result = dict(
            channel=mode,
            start=fmt(start),
            end=fmt(limit),
            seconds=round((limit - start).total_seconds(), 3),
            reply_seen=closed and limit == end,
            tool_events=dict(events),
            matched_usage_records=len(rows) if evidence else None,
            dispatch_boundary_records=len(boundary),
            output_tokens=total("output_tokens"),
            reasoning_within_output=total("reasoning_output_tokens"),
            input_tokens=total("input_tokens"),
            cached_within_input=total("cached_input_tokens"),
            observed="activity"
            if rows
            else (
                "no_usage_record"
                if evidence and closed and limit == end and not malformed
                else "unknown"
            ),
        )
        results.append(result)
    return {"malformed_lines": malformed, "windows": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Inspect one local JSONL / 只读核查一条本地对话")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", type=Path, help="Single local .jsonl file / 单个本地日志文件")
    group.add_argument("--thread", help="Local Codex thread UUID / 本地对话 UUID")
    parser.add_argument("--since", help="ISO 8601 question start / 起始时间")
    parser.add_argument("--until", help="ISO 8601 observation cutoff / 观察截止时间")
    parser.add_argument("--lang", choices=["en", "zh-CN"], default="en")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    def tr(a, b):
        return select(args.lang, a, b)

    try:
        target = args.file or locate(args.thread)
        if not target.is_file() or target.suffix != ".jsonl":
            raise ValueError()
        since = stamp(args.since) if args.since else None
        until = stamp(args.until) if args.until else None
        if since and until and since >= until:
            raise ValueError()
        with target.open("rb") as stream:
            data = analyze(stream, since, until)
    except (ValueError, sqlite3.Error, OSError, OverflowError, TypeError):
        parser.error(
            tr("Check the selected file, thread or time range.", "请核对所选文件、会话或时间范围。")
        )
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print(
        tr(
            "Local events only. Reasoning is included in output. No billing estimate.",
            "只统计本机事件。推理已包含在输出里，不代表计费金额。",
        )
    )
    if not data["windows"]:
        print(
            tr("No matching windows. Evidence unavailable.", "未找到可匹配的等待窗口，证据不足。")
        )
    for r in data["windows"]:
        name = (
            tr("TimeStop form", "TimeStop 表单")
            if r["channel"] == "form"
            else tr("Async question", "异步提问")
        )

        def value(name):
            return "?" if r[name] is None else str(r[name])

        print(f"{name}  {r['start']} → {r['end']}  ({r['seconds']}s)")
        print(
            "  "
            + tr("New usage records", "新增用量记录")
            + " "
            + value("matched_usage_records")
            + "  "
            + tr("output", "输出")
            + " "
            + value("output_tokens")
            + "  "
            + tr("of which reasoning", "其中推理")
            + " "
            + value("reasoning_within_output")
        )
        print(
            "  "
            + tr("Opening records counted separately", "单列提问边界记录")
            + " "
            + str(r["dispatch_boundary_records"])
            + "  "
            + tr("Tool completions", "工具完成事件")
            + " "
            + str(sum(r["tool_events"].values()))
        )
        if not r["reply_seen"]:
            print(
                "  "
                + tr("Reply outside observation window or unmatched.", "观察窗口内未匹配答复。")
            )
        if r["observed"] == "unknown":
            print("  " + tr("Evidence incomplete.", "证据不完整。"))
    if data["malformed_lines"]:
        print(tr("Skipped invalid lines", "跳过异常行"), data["malformed_lines"])


if __name__ == "__main__":
    main()
