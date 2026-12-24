"""A deterministic, loopback-only Responses stub. No API key, external destination or model."""

import contextlib
import http.server
import json
import sys
import threading
import time
import uuid

from events import approve_test_fixture
from host import disposable, source


class Wire:
    def __init__(self):
        self.requests = []
        self.plan = []
        self.got = threading.Event()
        self.release = threading.Event()
        instance = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                if self.path != "/v1/responses" or self.headers.get("Authorization"):
                    self.send_error(403)
                    return
                size = int(self.headers.get("Content-Length", 0))
                assert 0 < size < 10000000
                raw = self.rfile.read(size)
                assert "Content-Encoding" not in self.headers
                data = json.loads(raw)
                assert data["model"] == "no-model"
                instance.requests.append(data)
                if not instance.plan:
                    self.send_error(400, "No response planned")
                    return
                obj = instance.plan.pop(0)
                if obj == "wait":
                    instance.got.set()
                    if not instance.release.wait(12):
                        return
                    obj = "已结束"
                if obj == "quota":
                    resetting = int(time.time()) + 3600
                    raw = json.dumps(
                        {
                            "error": {
                                "type": "usage_limit_reached",
                                "message": "You've hit your usage limit.",
                                "code": "usage_limit_reached",
                                "resets_at": resetting,
                                "resets_in_seconds": 3600,
                            }
                        }
                    ).encode()
                    self.send_response(429)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                if callable(obj):
                    obj = obj(data)
                if isinstance(obj, str):
                    obj = dict(
                        id="msg_" + uuid.uuid4().hex,
                        type="message",
                        role="assistant",
                        phase="final_answer",
                        status="completed",
                        content=[dict(type="output_text", text=obj, annotations=[])],
                    )
                raw = stream(obj)
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Content-Length", str(len(raw)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(raw)
                except (ConnectionResetError, BrokenPipeError):
                    pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.endpoint = "http://127.0.0.1:" + str(self.server.server_address[1]) + "/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.release.set()
        self.server.shutdown()
        self.server.server_close()

    @property
    def count(self):
        return len(self.requests)


def stream(item):
    rid = "resp_" + uuid.uuid4().hex
    added = {**item, "status": "in_progress"}
    if item["type"] == "message":
        added["content"] = []
    elif item["type"] == "function_call":
        added["arguments"] = ""
    events = [
        dict(type="response.created", response=dict(id=rid, status="in_progress")),
        dict(type="response.output_item.added", output_index=0, item=added),
        dict(type="response.output_item.done", output_index=0, item=item),
        dict(
            type="response.completed",
            response=dict(
                id=rid,
                status="completed",
                output=[item],
                usage=dict(
                    input_tokens=17,
                    input_tokens_details={"cached_tokens": 0},
                    output_tokens=4,
                    output_tokens_details={"reasoning_tokens": 0},
                    total_tokens=21,
                ),
            ),
        ),
    ]
    return "".join(
        "event: "
        + e["type"]
        + "\ndata: "
        + json.dumps(dict(sequence_number=i, **e), ensure_ascii=False)
        + "\n\n"
        for i, e in enumerate(events)
    ).encode()


@contextlib.contextmanager
def local():
    w = Wire()
    try:
        with disposable() as h:
            h.conf.write_text(h.conf.read_text().replace("http://127.0.0.1:1/v1", w.endpoint))
            approve_test_fixture(h)
            yield h, w
    finally:
        w.close()


def state(h, tid):
    sys.path.insert(0, str(source / "scripts"))
    from storage import Store

    files = list(h.profile.rglob("timestop-v2.sqlite3"))
    if not files:
        return None
    assert len(files) == 1
    return Store(tid, files[0].parent, "hook-codex").read()
