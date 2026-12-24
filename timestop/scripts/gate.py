"""Optional host-side model dispatch gate. All model attempts must enter this gate."""

import contextlib
import secrets
import time

from questions import encode, parse_batch
from storage import Store, digest


class Paused(RuntimeError):
    """Return control to the host. Do not convert this exception to a model message."""


class TimeStop:
    def __init__(self, session, root=None):
        self.store = Store(session, root, "dispatch")

    @staticmethod
    def view(s):
        reasons = [k for k in ("manual", "pending", "quota") if s.get(k)]
        return dict(
            allowed=not reasons and not s.get("running"),
            holds=reasons,
            in_flight=bool(s.get("running")),
            attempts=s.get("attempts", 0),
            checkpoint=s.get("checkpoint", ""),
            earliest_reset=s.get("reset"),
            quota_id=s.get("quota_id"),
            batch_id=s.get("pending"),
            required=s.get("count", 0),
        )

    def status(self):
        return self.view(self.store.read() or {})

    def pause(self):
        with self.store.edit() as s:
            s["manual"] = True
            return self.view(s)

    def resume(self):
        # This cannot dismiss unanswered questions or a quota hold.
        with self.store.edit() as s:
            s.pop("manual", None)
            return self.view(s)

    def checkpoint(self, note):
        if not isinstance(note, str) or len(note) > 2048:
            raise ValueError("Checkpoint too long")
        with self.store.edit() as s:
            s["checkpoint"] = note

    def quota_hit(self, earliest_reset=None):
        if earliest_reset is not None and (type(earliest_reset) is not int or earliest_reset < 0):
            raise ValueError("Use integer Unix time")
        with self.store.edit() as s:
            s.update(
                quota=True,
                quota_id=secrets.token_hex(16),
                reset=max(s.get("reset") or 0, earliest_reset or 0) or None,
            )
            return self.view(s)

    def quota_available(self, quota_id, *, verified):
        # Only call this after a fresh host-owned quota check. Clock time alone is not proof.
        with self.store.edit() as s:
            if not quota_id or quota_id != s.get("quota_id"):
                raise Paused("Stale quota verification")
            if verified is True and (s.get("reset") or 0) <= time.time():
                s.pop("quota", None)
                s.pop("quota_id", None)
                s.pop("reset", None)
            return self.view(s)

    def ask(self, questions):
        batch = parse_batch(questions)
        with self.store.edit() as s:
            if s.get("pending"):
                raise Paused("Question batch still pending")
            s["pending"] = secrets.token_hex(16)
            s["count"] = len(batch)
            s["batch_digest"] = digest(encode([[q.text, list(q.options)] for q in batch]))
            return s["pending"]

    def answer(self, identifier, questions, answers):
        batch = parse_batch(questions)
        with self.store.edit() as s:
            if (
                not identifier
                or s.get("pending") != identifier
                or s.get("batch_digest")
                != digest(encode([[q.text, list(q.options)] for q in batch]))
            ):
                raise Paused("Expired or different question batch")
            if (
                not isinstance(answers, list)
                or len(answers) != len(batch)
                or not all(q.accepts(v) for q, v in zip(batch, answers))
            ):
                raise Paused("Missing or invalid answer")
            for key in ("pending", "count", "batch_digest"):
                s.pop(key, None)
            return self.view(s)

    @contextlib.contextmanager
    def request(self):
        """Reserve a single attempt. Hold this context until the entire stream ends."""
        lease = secrets.token_hex(16)
        with self.store.edit() as s:
            if not self.view(s)["allowed"]:
                raise Paused("Request not admitted")
            s.update(running=lease, attempts=s.get("attempts", 0) + 1)
        try:
            yield
        finally:
            with self.store.edit() as s:
                if s.get("running") == lease:
                    s.pop("running")

    def recover(self, *, confirmed_stopped):
        """A crashed host leaves an occupied slot. Recovery deliberately keeps a manual hold."""
        if confirmed_stopped is not True:
            raise Paused("Verify the old process has stopped")
        with self.store.edit() as s:
            s.pop("running", None)
            s["manual"] = True
            return self.view(s)
