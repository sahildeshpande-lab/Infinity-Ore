"""Pattern and safety data models."""
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class SafetyEnvelope:
    max_amp: float = 0.85
    max_current_a: float = 1.5
    max_temp_c: float = 60.0
    min_freq_hz: float = 50.0
    max_freq_hz: float = 500.0
    sample_rate_hz: int = 48000

    @property
    def nyquist_hz(self) -> float:
        return self.sample_rate_hz / 2.0


@dataclass(frozen=True)
class OscillationParams:
    freq_hz: float
    amp: float
    phase_rad: float = 0.0
    duration_ms: float = 50.0
    waveform: Literal["sine", "pulse", "am", "fm"] = "sine"


@dataclass(frozen=True)
class PatternPackage:
    package_id: str
    modes: list
    safety: SafetyEnvelope
    energy_estimate_j: float
    label: str = "valid"
    source_pattern_id: str = ""
