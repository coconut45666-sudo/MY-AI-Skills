"""Control an application that explicitly routes model dispatch through gate.TimeStop."""

import argparse
import os
import sqlite3
import sys

from gate import TimeStop
from questions import select


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Control a connected dispatch gate / 管理已接入请求控制的程序"
    )
    parser.add_argument(
        "operation",
        choices=("pause", "resume", "status"),
        help="Pause, resume, status / 暂停、继续、状态",
    )
    parser.add_argument("--session", required=True, help="Host session ID / 接入程序中的会话标识")
    parser.add_argument("--lang", default="en", choices=("en", "zh-CN"))
    args = parser.parse_args(argv)

    def tr(a, b):
        return select(args.lang, a, b)

    if hasattr(os, "umask"):
        os.umask(0o077)
    try:
        gate = TimeStop(args.session)
        s = getattr(gate, args.operation)()
    except (OSError, ValueError, sqlite3.Error):
        parser.error(
            tr("Check the session ID and local state directory.", "请检查会话标识和本地状态目录。")
        )
    notices = {
        "manual": tr("manual hold", "手动暂停"),
        "quota": tr("quota", "等待额度"),
        "pending": tr("questions", "等待回答"),
    }
    print(tr("TimeStop · Integrated applications only", "TimeStop · 仅限已接入的应用"))
    print(tr("Admitted attempts", "已放行请求次数"), s["attempts"])
    print(
        tr("Active holds", "暂停原因"),
        ", ".join(notices[x] for x in s["holds"]) or tr("none", "无"),
    )
    if s["in_flight"]:
        print(
            tr(
                "An admitted request or a stale reservation remains. Verify termination with the host.",
                "仍有已放行的请求或未释放的记录。请在宿主核实是否已经停止。",
            )
        )
    elif s["allowed"]:
        print(
            tr(
                "Eligible for the next dispatch. This command does not submit anything.",
                "现在可由宿主发起下一次请求。此命令不会代发消息。",
            )
        )
    else:
        print(tr("New attempts through this gate are blocked.", "此控制器会阻止经过它的新请求。"))
    if not s["attempts"]:
        print(
            tr(
                "No use by a host has been observed. This does not pause an arbitrary desktop client.",
                "尚未观察到宿主使用记录，不能据此判断桌面客户端已经暂停。",
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
