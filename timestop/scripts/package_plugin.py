"""Build a local Codex marketplace or Claude Code plugin. No installation or account access."""

import argparse
import json
import os
import shlex
import shutil
import sys
from pathlib import Path

from hooks import ASK_NAMES, ASYNC_NAMES
from questions import VERSION, select

ROOT = Path(__file__).resolve().parents[1]
ID = "timestop-native@timestop-local"
NAME = "timestop-native"
PROG = ("hooks.py", "storage.py", "questions.py", "mcp_bridge.py")


def dump(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build(dest, lang="en", host="codex"):
    dest = Path(dest).expanduser().resolve()
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(dest)
    if host not in ("codex", "claude"):
        raise ValueError("Unsupported host")
    codex = host == "codex"
    title = select(lang, "TimeStop · Current chat", "TimeStop · 原对话")
    detail = select(
        lang,
        "Wait for a complete set of answers and protect interrupted local chats.",
        "在已有本地对话中集中提问、等待答全，保留中断和额度状态。",
    )
    folder = dest / "plugins" / NAME if codex else dest
    for piece in PROG:
        (folder / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "scripts" / piece, folder / "scripts" / piece)
    skills = folder / "skills" / "timestop"
    skills.mkdir(parents=True, exist_ok=True)
    selected = ROOT / ("SKILL.zh-CN.md" if lang == "zh-CN" else "SKILL.en.md")
    local = (selected if selected.is_file() else ROOT / "SKILL.md").read_text(encoding="utf-8")
    (skills / "SKILL.md").write_text(local, encoding="utf-8")
    for src in (ROOT / "references").glob("*.md"):
        (skills / "references").mkdir(exist_ok=True)
        shutil.copyfile(src, skills / "references" / src.name)
    if codex:
        meta = ROOT / "agents" / ("openai.zh-CN.yaml" if lang == "zh-CN" else "openai.en.yaml")
        (skills / "agents").mkdir(exist_ok=True)
        shutil.copyfile(
            meta if meta.is_file() else ROOT / "agents/openai.yaml", skills / "agents/openai.yaml"
        )
        dump(
            dest / ".agents/plugins/marketplace.json",
            {
                "name": "timestop-local",
                "interface": {"displayName": title},
                "plugins": [
                    {
                        "name": NAME,
                        "source": {"source": "local", "path": "./plugins/" + NAME},
                        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                        "category": "Productivity",
                    }
                ],
            },
        )
        dump(
            folder / ".codex-plugin/plugin.json",
            {
                "name": NAME,
                "version": VERSION,
                "description": detail,
                "author": {"name": "TimeStop"},
                "skills": "./skills/",
                "mcpServers": "./.mcp.json",
                "hooks": "./hooks/hooks.json",
                "interface": {
                    "displayName": title,
                    "shortDescription": detail,
                    "category": "Productivity",
                    "brandColor": "#0D8076",
                    "defaultPrompt": select(
                        lang,
                        ["TimeStop on", "TimeStop status", "TimeStop resume"],
                        ["开启时停", "时停状态", "时停继续"],
                    ),
                },
            },
        )
    else:
        dump(
            folder / ".claude-plugin/plugin.json",
            {"name": NAME, "version": VERSION, "description": detail},
        )
    interpreter = os.path.abspath(sys.executable)
    extra = ["--zh"] if lang == "zh-CN" else []
    mcp = {
        "command": interpreter,
        "args": ["-B", "-E", "-s", "./scripts/mcp_bridge.py", *extra],
        "cwd": "./",
        "tool_timeout_sec": 86400,
    }
    if not codex:
        mcp = {
            "command": interpreter,
            "args": ["-B", "-E", "-s", "${CLAUDE_PLUGIN_ROOT}/scripts/mcp_bridge.py", *extra],
        }
    dump(folder / ".mcp.json", {"mcpServers": {NAME: mcp}})
    if os.name == "nt" and codex:
        if any(ch in interpreter for ch in '"\n\r%&|<>^!'):
            raise ValueError("Use a simple Python executable path")
        # The Windows hook command uses cmd.exe expansion. Verify on the target OS before use.
        command = '"' + interpreter + '" -B -E -s "%PLUGIN_ROOT%\\scripts\\hooks.py"'
    else:
        var = "$PLUGIN_ROOT" if codex else "${CLAUDE_PLUGIN_ROOT}"
        command = shlex.quote(interpreter) + ' -B -E -s "' + var + '/scripts/hooks.py"'
    if not codex:
        command += " --claude"
    if extra:
        command += " --zh"
    hooks = {}
    events = ["UserPromptSubmit", "Stop", "PreToolUse", "PostToolUse", "SessionStart"]
    if codex:
        events.extend(["Interrupt", "PreModelRequest", "PostModelRequest"])
    for event in events:
        rule = {
            "hooks": [
                {"type": "command", "command": command, "timeout": 2 if event == "Interrupt" else 5}
            ]
        }
        if event in ("PreToolUse", "PostToolUse"):
            names = ASK_NAMES | (ASYNC_NAMES if event == "PreToolUse" else set())
            rule["matcher"] = "^(" + "|".join(sorted(n.replace(".", "\\.") for n in names)) + ")$"
        elif event == "SessionStart":
            rule["matcher"] = "^(resume|compact)$"
        hooks[event] = [rule]
    dump(folder / "hooks/hooks.json", {"hooks": hooks})
    return folder


def main():
    parser = argparse.ArgumentParser(
        description="Build a local plugin / 构建本机插件（不修改个人配置）"
    )
    parser.add_argument("--out", type=Path, required=True, help="Empty output directory / 空目录")
    parser.add_argument("--lang", choices=["en", "zh-CN"], default="en")
    parser.add_argument("--host", choices=["codex", "claude"], default="codex")
    args = parser.parse_args()
    try:
        folder = build(args.out, args.lang, args.host)
    except FileExistsError:
        parser.error(
            select(args.lang, "Please choose an empty output directory.", "请选择新的空目录。")
        )
    print(
        select(args.lang, "Built locally. Nothing installed.", "已在本机构建，尚未安装。"), folder
    )


if __name__ == "__main__":
    main()
