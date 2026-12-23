"""Deterministic tick engine with state machine and event log."""
from enum import Enum, auto
from dataclasses import dataclass, field


class State(Enum):
    IDLE = auto()
    RUNNING = auto()
    QUARANTINED = auto()
    HALTED = auto()


@dataclass
class Engine:
    dt_ms: float = 10.0
    tick_count: int = 0
    state: State = State.IDLE
    events: list = field(default_factory=list)

    def step(self) -> bool:
        if self.state == State.HALTED:
            return False
        self.tick_count += 1
        self.emit("tick", {"dt_ms": self.dt_ms})
        return True

    def quarantine(self, reason: str):
        self.state = State.QUARANTINED
        self.emit("quarantine", {"reason": reason})

    def halt(self, reason: str):
        self.state = State.HALTED
        self.emit("halt", {"reason": reason})

    def reset(self):
        if self.state == State.QUARANTINED:
            self.state = State.RUNNING
            self.emit("reset", {})

    def emit(self, kind: str, data: dict):
        self.events.append({"tick": self.tick_count, "kind": kind, "data": data})
