"""Count attempts received by a simple loopback HTTP service, including a race."""

import concurrent.futures
import http.client
import http.server
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from gate import Paused, TimeStop


class WireGate(unittest.TestCase):
    def test_actual_http_boundary(self):
        count = []
        opened = threading.Event()
        release = threading.Event()

        class Fake(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                count.append(self.path)
                if self.path == "/running":
                    opened.set()
                    if not release.wait(6):
                        return
                self.send_response(204)
                self.end_headers()

        with (
            tempfile.TemporaryDirectory() as root,
            http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake) as server,
        ):
            gate = TimeStop("gateHTTP", root)
            threading.Thread(target=server.serve_forever, daemon=True).start()

            def send(route):
                g = TimeStop("gateHTTP", root)
                try:
                    with g.request():
                        client = http.client.HTTPConnection(*server.server_address, timeout=7)
                        try:
                            client.request("POST", route, body=b"")
                            return client.getresponse().status
                        finally:
                            client.close()
                except Paused:
                    return None

            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                    running = pool.submit(send, "/running")
                    self.assertTrue(opened.wait(4))
                    self.assertTrue(gate.pause()["in_flight"])
                    self.assertIsNone(send("/locked"))
                    self.assertEqual(count, ["/running"])
                    release.set()
                    self.assertEqual(running.result(timeout=5), 204)
                    self.assertFalse(gate.status()["in_flight"])
                    token = gate.ask(["A", "B"])
                    qid = gate.quota_hit()["quota_id"]
                    self.assertTrue(
                        all(status is None for status in pool.map(send, ["/held"] * 40))
                    )
                    gate.resume()
                    self.assertIsNone(send("/waiting"))
                    with self.assertRaises(Paused):
                        gate.answer(token, ["A", "B"], ["one", " "])
                    self.assertIsNone(send("/partial"))
                    gate.answer(token, ["A", "B"], ["one", "two"])
                    self.assertIsNone(send("/quota"))
                    gate.quota_available(qid, verified=True)
                    self.assertEqual(send("/resumed"), 204)
                    self.assertEqual(count, ["/running", "/resumed"])
                    self.assertEqual(gate.status()["attempts"], 2)
                    # The intentionally unguarded call demonstrates the scope limit.
                    gate.pause()
                    client = http.client.HTTPConnection(*server.server_address, timeout=3)
                    client.request("POST", "/unwrapped", body=b"")
                    self.assertEqual(client.getresponse().status, 204)
                    client.close()
                    self.assertEqual(count, ["/running", "/resumed", "/unwrapped"])
            finally:
                release.set()
                server.shutdown()


if __name__ == "__main__":
    unittest.main()
