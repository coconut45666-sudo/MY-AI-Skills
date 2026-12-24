"""Local Codex compatibility test. Disposable profile, dummy provider, no credentials."""

import contextlib
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from install_codex import VERSION, codex

source = Path(__file__).resolve().parents[1]

exe = codex()
plugin_id = "timestop-native@timestop-local"
package = Path(os.environ.get("TS_MARKETPLACE", str(source.parent / "Marketplace"))).resolve()


class Host:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.cwd = self.folder / "workspace"
        self.profile = self.folder / "profile"
        self.home = self.folder / "home"
        tmp = self.folder / "tmp"
        for p in (self.profile, self.home, self.cwd, tmp):
            p.mkdir(mode=0o700)
        self.env = dict(
            PATH="/usr/bin:/bin:/usr/sbin:/sbin",
            HOME=str(self.home),
            CODEX_HOME=str(self.profile),
            HTTPS_PROXY="http://127.0.0.1:1",
            HTTP_PROXY="http://127.0.0.1:1",
            ALL_PROXY="http://127.0.0.1:1",
            NO_PROXY="127.0.0.1,localhost",
            LANG="en_US.UTF-8",
            TMPDIR=str(tmp),
            SHELL="/bin/sh",
            RUST_LOG="warn",
        )
        self.conf = self.profile / "config.toml"
        self.conf.write_text("""check_for_update_on_startup = false
cli_auth_credentials_store = "file"
model_provider = "isolated"
model = "no-model"
[model_providers.isolated]
name = "Not a real model"
base_url = "http://127.0.0.1:1/v1"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
[analytics]
enabled = false
[features]
memories = false
remote_plugin = false
""")
        self.proc = None

    def cli(self, *args):
        a = subprocess.run(
            [exe, *args], cwd=self.cwd, env=self.env, text=True, capture_output=True, timeout=25
        )
        if a.returncode:
            raise ValueError((args, a.returncode, a.stdout[:300], a.stderr[-540:]))
        return a.stdout

    def install(self):
        self.cli("plugin", "marketplace", "add", str(package))
        info = json.loads(self.cli("plugin", "add", plugin_id, "--json"))
        self.installed = Path(info["installedPath"])
        assert self.installed.is_relative_to(self.profile) and (
            (self.installed / "scripts/mcp_bridge.py").exists()
            or (info["version"] == "1.1.0" and (self.installed / "bin/TimeStopBridge").exists())
        )
        print("PASS   installed local plugin", info["version"], flush=True)

    def run(self):
        self.evt = []
        self.q = queue.Queue()
        self.num = 0
        self.errors = []
        self.proc = subprocess.Popen(
            [exe, "app-server", "--stdio"],
            cwd=self.cwd,
            env=self.env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )

        def reader(stream, q):
            for line in stream:
                q.put(json.loads(line))
            q.put(None)

        def err(stream, arr):
            for line in stream:
                arr.append(line)

        threading.Thread(target=reader, args=(self.proc.stdout, self.q), daemon=True).start()
        threading.Thread(target=err, args=(self.proc.stderr, self.errors), daemon=True).start()
        self.ask(
            "initialize",
            {
                "clientInfo": {"name": "test_native", "title": "Offline", "version": VERSION},
                "capabilities": {"experimentalApi": True},
            },
        )
        self.send({"method": "initialized"})

    def close(self):
        if not self.proc:
            return
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(timeout=3)
        if self.errors and os.environ.get("DEBUG"):
            print("logs", "".join(self.errors)[-1300:])
        self.proc = None

    def read(self, timeout=10):
        obj = self.q.get(timeout=timeout)
        if obj is None:
            raise ValueError("Unexpected exit")
        if "method" in obj:
            self.evt.append(obj)
        return obj

    def send(self, obj):
        self.proc.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def call(self, method, params):
        self.num += 1
        self.send({"id": self.num, "method": method, "params": params})
        return self.num

    def wait(self, n, server=None):
        end = time.monotonic() + 16
        while time.monotonic() < end:
            obj = self.read()
            if "method" in obj:
                if "id" in obj:
                    if not server:
                        raise RuntimeError(obj)
                    server(obj)
                continue
            assert obj["id"] == n, obj
            if "error" in obj:
                raise RuntimeError(obj["error"])
            return obj["result"]
        raise TimeoutError

    def ask(self, method, params, server=None):
        return self.wait(self.call(method, params), server)

    def thread(self):
        res = self.ask(
            "thread/start",
            {"cwd": str(self.cwd), "sandbox": "read-only", "approvalPolicy": "on-request"},
        )
        assert res["modelProvider"] == "isolated" and res["model"] == "no-model"
        return res["thread"]["id"]

    def list_hooks(self):
        return self.ask("hooks/list", {"cwds": [str(self.cwd)]})["data"][0]["hooks"]


@contextlib.contextmanager
def disposable():
    with tempfile.TemporaryDirectory(prefix="TimeStop Test ") as folder:
        h = Host(folder)
        try:
            h.install()
            h.run()
            yield h
        finally:
            h.close()
