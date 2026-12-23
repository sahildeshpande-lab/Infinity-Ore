"""Calibrated electromagnetic driver with safety limits."""
from dataclasses import dataclass
from ..patterns.models import SafetyEnvelope


@dataclass
class CalibratedEMDriver:
    safety: SafetyEnvelope
    current_a: float = 0.0
    temperature_c: float = 25.0
    is_halted: bool = False
    human_override: bool = False
    halt_reason: str = ""

    def set_current(self, target_a: float):
        if self.is_halted:
            raise RuntimeError(f"Driver halted: {self.halt_reason}")
        if self.human_override:
            raise RuntimeError("Human override active")
        if target_a > self.safety.max_current_a:
            raise ValueError(f"{target_a} A > max {self.safety.max_current_a} A")
        if target_a < 0:
            raise ValueError("Current cannot be negative")
        if self.temperature_c > self.safety.max_temp_c:
            raise ValueError(f"{self.temperature_c} °C > max {self.safety.max_temp_c} °C")
        self.current_a = target_a

    def update_temperature(self, new_temp_c: float):
        self.temperature_c = new_temp_c
        if self.temperature_c > self.safety.max_temp_c:
            self.emergency_halt("Thermal limit exceeded")

    def emergency_halt(self, reason: str):
        self.is_halted = True
        self.current_a = 0.0
        self.halt_reason = reason

    def reset(self):
        if self.human_override:
            raise RuntimeError("Cannot reset while human override active")
        self.is_halted = False
        self.current_a = 0.0
        self.halt_reason = ""

    def set_human_override(self, active: bool):
        self.human_override = active
        if active:
            self.emergency_halt("Human override activated")
