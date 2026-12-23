"""Structured logging for telemetry and events."""
import json
from datetime import datetime


class TelemetryLogger:
    def __init__(self, log_file: str = None):
        self.log_file = log_file
        self.entries: list = []

    def log(self, kind: str, data: dict):
        entry = {"timestamp": datetime.utcnow().isoformat(), "kind": kind, "data": data}
        self.entries.append(entry)
        if self.log_file:
            with open(self.log_file, "a") as f:
                f.write(json.dumps(entry) + "\n")

    def export(self) -> str:
        return json.dumps(self.entries, indent=2)
