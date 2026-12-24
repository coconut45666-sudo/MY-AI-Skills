"""Exercise actual, newly created test threads in the disposable harness only."""

import json
from pathlib import Path

from host import plugin_id


def approve_test_fixture(h):
    if (
        not __debug__
        or not h.folder.name.startswith("TimeStop Test ")
        or h.folder / "profile" != h.profile
        or h.conf != h.profile / "config.toml"
        or Path(h.env["CODEX_HOME"]) != h.profile
        or h.profile.is_symlink()
        or h.conf.is_symlink()
    ):
        raise RuntimeError("Hook fixtures can only run in a temporary test profile")
    items = h.list_hooks()
    assert items and all(
        x["pluginId"] == plugin_id and x["trustStatus"] == "untrusted" for x in items
    )
    assert h.folder.name.startswith("TimeStop Test ") and h.profile == h.folder / "profile"
    assert h.conf.is_relative_to(h.folder) and not h.conf.is_symlink()
    h.close()
    # This applies solely to the package we just built in a temporary test CODEX_HOME.
    with h.conf.open("a") as f:
        for item in items:
            f.write(
                "\n[hooks.state."
                + json.dumps(item["key"])
                + "]\ntrusted_hash = "
                + json.dumps(item["currentHash"].split("/")[0])
                + "\ntrusted_content_hash = "
                + json.dumps(item["currentHash"].split("/")[1])
                + "\n"
            )
    h.run()
    assert all(x["trustStatus"] == "trusted" for x in h.list_hooks())


def turn(h, tid, content, interrupt=False):
    start = len(h.evt)
    tid0 = h.ask(
        "turn/start",
        {"threadId": tid, "input": [{"type": "text", "text": content, "text_elements": []}]},
    )["turn"]["id"]
    if interrupt:
        h.ask("turn/interrupt", {"threadId": tid, "turnId": tid0})
    while not any(
        x["method"] == "turn/completed" and x["params"]["turn"]["id"] == tid0 for x in h.evt[start:]
    ):
        obj = h.read(timeout=15)
        if "id" in obj:
            raise ValueError(obj)
    return h.evt[start:]
