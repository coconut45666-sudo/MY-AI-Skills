"""Interactive local setup. Every registration change needs an explicit choice and confirmation."""

import argparse
import subprocess
import sys
from pathlib import Path

from questions import VERSION, select


def setup(lang, ask=input, run=subprocess.run):
    def tr(a, b):
        return select(lang, a, b)

    print("\nTimeStop", VERSION, "·", tr("Local Codex setup", "Codex 本机设置"))
    print(
        tr(
            "Finish or stop active work first. Existing conversations stay in Codex.",
            "请先让正在运行的任务结束或停止。已有对话保留在 Codex 中。",
        )
    )
    print(
        tr(
            "1   Install or replace the TimeStop plugin in your current local profile",
            "1   在本机当前配置中安装或替换 TimeStop 插件",
        )
    )
    print(
        tr(
            "2   Restore the original macOS 1.1 registration if it is still available",
            "2   恢复 macOS 原有的 1.1 插件（需保留原目录）",
        )
    )
    print(
        tr(
            "3   Remove this version's registration but keep local data",
            "3   取消当前版本的注册，保留本地数据",
        )
    )
    print(tr("Enter   Close without changes", "回车   退出，不作修改"))
    action = {"1": "install", "2": "restore-1.1", "3": "remove"}.get(ask("> ").strip())
    if not action:
        return 0
    cmd = [
        sys.executable,
        "-B",
        "-E",
        "-s",
        str(Path(__file__).with_name("install_codex.py")),
        "--lang",
        lang,
        "--action",
        action,
    ]
    preview = run(cmd)
    if preview.returncode:
        return preview.returncode
    print(
        tr(
            "Hooks can receive prompt and tool events. Review the eight TimeStop commands in Codex before enabling.",
            "钩子可接收提示和工具事件。请在 Codex 里审核时停的八项钩子命令后再启用。",
        )
    )
    answer = ask(
        tr(
            "Type YES to apply this local change, or press Enter to exit. ",
            "确定要执行这项本机变更，输入 YES 并回车。直接回车即可退出。 ",
        )
    )
    if answer.strip() != "YES":
        print(tr("Cancelled. No change was applied.", "已取消，没有应用变更。"))
        return 0
    result = run(cmd + ["--apply"])
    if result.returncode == 0 and action == "install":
        print(
            tr(
                'After reopening Codex, send "TimeStop on" alone, then "TimeStop status". Check for version '
                + VERSION
                + ".",
                "重开 Codex 后单独发送「开启时停」，再发送「时停状态」，核对版本号 "
                + VERSION
                + "。",
            )
        )
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="TimeStop local setup / 本机设置")
    parser.add_argument("--lang", choices=["en", "zh-CN"])
    a = parser.parse_args()
    try:
        lang = a.lang
        if not lang:
            value = input("1   English\n2   简体中文\n> ").strip()
            if value not in ("1", "2"):
                return 0
            lang = "zh-CN" if value == "2" else "en"
        return setup(lang)
    except (KeyboardInterrupt, EOFError):
        return 130


if __name__ == "__main__":
    sys.exit(main())
