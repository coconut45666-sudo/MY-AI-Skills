"""Preview by default. Use the official local plugin CLI only on explicit --apply."""

import argparse
import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path

from package_plugin import ID, NAME, build
from questions import VERSION, select
from storage import base_dir

MARKET = "timestop-local"
SUPPORTED_LOCAL_BUILDS = (VERSION, "2.0.0-rc.1")


class Manager:
    def __init__(self, cli, root, env=None):
        self.cli = cli
        self.root = Path(root).resolve()
        self.env = env

    def run(self, *args):
        result = subprocess.run(
            [self.cli, "plugin", *args],
            env=self.env,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=35,
        )
        if result.returncode:
            raise RuntimeError("Codex plugin command failed")
        return json.loads(result.stdout) if "--json" in args else {}

    def current(self):
        listing = self.run("marketplace", "list", "--json")
        if not isinstance(listing.get("marketplaces"), list):
            raise ValueError()
        entry = next((r for r in listing["marketplaces"] if r.get("name") == MARKET), None)
        if entry is None:
            return None
        info = entry["marketplaceSource"]
        if info["sourceType"] != "local":
            raise ValueError()
        path = Path(info["source"]).resolve()
        # A same-name marketplace with additional plugins is never replaced.
        doc = json.loads((path / ".agents/plugins/marketplace.json").read_text(encoding="utf-8"))
        if (
            doc["name"] != MARKET
            or len(doc["plugins"]) != 1
            or doc["plugins"][0]["name"] != NAME
            or doc["plugins"][0]["source"] != {"source": "local", "path": "./plugins/" + NAME}
        ):
            raise ValueError()
        return path

    def installed(self):
        listing = self.run("list", "--json")
        if not isinstance(listing.get("installed"), list):
            raise ValueError()
        return next((row for row in listing["installed"] if row.get("pluginId") == ID), None)

    def switch(self, target, expected):
        before = self.current()
        previous = self.installed()
        if previous and (not before or not previous["enabled"]):
            raise ValueError()
        if before and not previous:
            raise ValueError()
        if before and expected != VERSION and previous["version"] != VERSION:
            raise ValueError()
        if before and previous["version"] not in (*SUPPORTED_LOCAL_BUILDS, "1.1.0"):
            raise ValueError()
        if before and previous["version"] == "1.1.0":
            canonical = (
                Path.home()
                / "Library"
                / "Application Support"
                / "TimeStop"
                / "Native"
                / "1.1.0"
                / "Marketplace"
            )
            if self.env is None and before != canonical.resolve():
                raise ValueError()
        if (
            before
            and previous["version"] in SUPPORTED_LOCAL_BUILDS
            and self.root not in before.parents
        ):
            raise ValueError()
        if before == target and previous and previous["version"] == expected:
            return
        if before:
            self.run("marketplace", "remove", MARKET, "--json")
        added = False
        try:
            self.run("marketplace", "add", str(target))
            added = True
            result = self.run("add", ID, "--json")
            check = self.installed()
            if (
                not check
                or check["version"] != expected
                or not check["enabled"]
                or result["version"] != expected
            ):
                raise RuntimeError()
            if self.current() != target:
                raise RuntimeError()
        except Exception as exc:
            if added:
                if not before and self.installed():
                    self.run("remove", ID, "--json")
                self.run("marketplace", "remove", MARKET, "--json")
            if before:
                self.run("marketplace", "add", str(before))
                self.run("add", ID, "--json")
            raise RuntimeError("Installation failed") from exc

    def install(self, lang):
        out = self.root / (VERSION + "-" + lang + "-" + uuid.uuid4().hex[:8])
        build(out, lang)
        self.switch(out, VERSION)

    def remove(self):
        before = self.current()
        row = self.installed()
        if not row or not before or row["version"] != VERSION or self.root not in before.parents:
            raise ValueError()
        self.run("remove", ID, "--json")
        self.run("marketplace", "remove", MARKET, "--json")
        if self.current() or self.installed():
            raise RuntimeError()


def codex():
    extra = [
        "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
        "/Applications/Codex.app/Contents/Resources/codex",
    ]
    return next(
        (x for x in extra if os.path.isfile(x) and os.access(x, os.X_OK)), None
    ) or shutil.which("codex")


def main():
    p = argparse.ArgumentParser(description="TimeStop for local Codex / Codex 本地时停插件")
    p.add_argument("--lang", choices=("en", "zh-CN"), default="en")
    p.add_argument("--apply", action="store_true", help="Apply the change / 执行本机变更")
    p.add_argument("--action", choices=("install", "remove", "restore-1.1"), default="install")
    a = p.parse_args()

    def tr(x, y):
        return select(a.lang, x, y)

    if not codex():
        p.error(tr("Codex CLI not found.", "未找到 Codex CLI。"))
    m = Manager(codex(), base_dir() / "marketplaces")
    try:
        row = m.installed()
        print(tr("Current version", "当前版本"), row["version"] if row else tr("absent", "未安装"))
        print(
            tr("Requested action", "将执行的操作"),
            a.action,
            VERSION if a.action == "install" else "",
        )
        if not a.apply:
            print(
                tr(
                    "Preview only. Add --apply to change the local registration. No hook is automatically trusted.",
                    "仅预览。加 --apply 才会变更本机插件，钩子仍需本人审核。",
                )
            )
            return
        if a.action == "install":
            m.install(a.lang)
        elif a.action == "remove":
            m.remove()
        else:
            old = (
                Path.home()
                / "Library"
                / "Application Support"
                / "TimeStop"
                / "Native"
                / "1.1.0"
                / "Marketplace"
            )
            if not old.is_dir() or not row or row["version"] != VERSION:
                raise ValueError()
            m.switch(old.resolve(), "1.1.0")
        print(
            tr(
                "Registration verified. Reopen Codex. Review the TimeStop hooks if prompted.",
                "登记已核实。重开 Codex，按提示审核 TimeStop 钩子。",
            )
        )
    except (KeyError, ValueError, RuntimeError, OSError, subprocess.SubprocessError):
        p.error(
            tr(
                "Unable to verify the installation. Check the local source, version and Codex plugin list. Nothing was published.",
                "无法核实安装。请检查本机来源、版本和 Codex 插件列表。没有发布到网络。",
            )
        )


if __name__ == "__main__":
    main()
