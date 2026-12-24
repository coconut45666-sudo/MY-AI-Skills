"""Run actual Codex with test-only identities, scripted responses and a loopback endpoint."""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from install_codex import VERSION, Manager, codex
from package_plugin import NAME, build

ROOT = Path(__file__).resolve().parents[1]


def roundtrip():
    """Exercise the installer against an empty disposable plugin registry only."""
    from host import Host

    with tempfile.TemporaryDirectory(prefix="TimeStop Test ") as folder:
        h = Host(folder)
        if Path(h.env["CODEX_HOME"]) != h.folder / "profile" or h.profile.is_symlink():
            raise RuntimeError("Expected a disposable registry")
        m = Manager(codex(), h.folder / "marketplaces", h.env)
        assert not m.installed() and not m.current()
        # A 1.1-shaped registration fixture, without any third-party code or account.
        src = h.folder / "legacy"
        manifest = build(src, "en") / ".codex-plugin" / "plugin.json"
        content = json.loads(manifest.read_text(encoding="utf-8"))
        content["version"] = "1.1.0"
        manifest.write_text(json.dumps(content), encoding="utf-8")
        m.switch(src, "1.1.0")
        m.install("zh-CN")
        first = m.current()
        assert m.installed()["version"] == VERSION
        assert "原对话" in (first / "plugins" / NAME / ".codex-plugin" / "plugin.json").read_text(
            encoding="utf-8"
        )
        try:
            m.switch(h.folder / "missing", VERSION)
        except RuntimeError:
            pass
        else:
            raise AssertionError("Unknown source accepted")
        assert m.current() == first and m.installed()["enabled"]
        m.switch(src, "1.1.0")
        assert m.current() == src and m.installed()["version"] == "1.1.0"
        m.install("en")
        assert m.installed()["version"] == VERSION
        m.remove()
        assert not m.installed() and not m.current() and src.is_dir()
        # Exercise the upgrade path from the trial build in a separate local registry.
        trial = m.root / "trial"
        manifest = build(trial, "zh-CN") / ".codex-plugin" / "plugin.json"
        content = json.loads(manifest.read_text(encoding="utf-8"))
        content["version"] = "2.0.0-rc.1"
        manifest.write_text(json.dumps(content), encoding="utf-8")
        m.switch(trial, content["version"])
        assert m.installed()["version"] == content["version"]
        m.install("zh-CN")
        assert m.installed()["version"] == VERSION and m.current() != trial
        assert trial.is_dir()
        m.remove()
        assert not m.installed() and not m.current()
        print("PASS   upgrade a registered trial build to the stable plugin")
        print(
            "PASS   disposable plugin registry / simulated upgrade / failed switch rollback / restore / reinstall / remove"
        )


def english():
    from flow import local, state, turn
    from release import command

    with local() as (h, w):
        t = h.thread()
        command(h, w, t, "TimeStop on", "Enabled")
        command(h, w, t, "TimeStop text", "Text questions")
        w.plan = ["[[TIMESTOP WAIT 2]]\n1. Format? A) PDF B) HTML\n2. Title?"]
        turn(h, t, "Please ask me")
        assert "TimeStop is active" in str(w.requests[-1]["input"])
        command(h, w, t, "1. PDF", "Incomplete")
        command(h, w, t, "TimeStop pause", "locked")
        command(h, w, t, "1. PDF\n2. Field notes", "Still paused")
        w.plan = ["OK"]
        turn(h, t, "Resume: 1. PDF\n2. Field notes")
        assert w.count == 2 and not state(h, t)["pending"]
        command(h, w, t, "TimeStop off", "Off")
        print(
            "PASS   English activation / numbered decisions / manual hold / explicit complete reply"
        )


def main():
    if not __debug__:
        raise RuntimeError("Run tests without -O")
    parser = argparse.ArgumentParser(description="Offline Codex integration tests / Codex 隔离测试")
    parser.add_argument(
        "--seconds", type=int, default=0, help="Observe a real pending request / 等待观察秒数"
    )
    parser.add_argument("--lang", choices=["en", "zh-CN"], default="en")
    args = parser.parse_args()
    if not 0 <= args.seconds <= 3600:
        parser.error("0..3600")
    if not codex():
        parser.error("Local Codex CLI required / 需要本机 Codex CLI")
    if os.name == "nt":
        parser.error("This isolated test harness currently needs a POSIX system.")
    with tempfile.TemporaryDirectory(prefix="TimeStop Build ") as home:
        market = Path(home) / "market"
        build(market, args.lang)
        os.environ["TS_MARKETPLACE"] = str(market)
        from async_control import run
        from forms import main as exercise_forms
        from release import full
        from repeated import repeated

        roundtrip()
        english()
        full(args.seconds)
        exercise_forms(0)
        repeated()
        run()
        print("PASS   TimeStop", VERSION, args.lang)


if __name__ == "__main__":
    main()
