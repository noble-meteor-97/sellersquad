"""Append-only JSONL audit log.

Every decision the squad makes — classification, shield verdict, draft,
escalation, halt — is recorded as one JSON object per line so a human can
replay exactly why the system did what it did.
"""

import json
import os
from datetime import datetime, timezone


class AuditLog:
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # Truncate per run: one file = one run's complete trace.
        open(path, "w", encoding="utf-8").close()
        self._seq = 0

    def record(self, event, **details):
        self._seq += 1
        entry = {
            "seq": self._seq,
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "event": event,
        }
        entry.update(details)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def read_all(self):
        if not os.path.exists(self.path):
            return []
        with open(self.path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]
