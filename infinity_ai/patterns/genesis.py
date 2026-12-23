"""Candidate pattern generator."""
import random
from typing import Optional
from .models import OscillationParams, SafetyEnvelope


class GenesisEngine:
    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)

    def generate_seed(
        self,
        safety: SafetyEnvelope,
        sensor_context: Optional[dict] = None,
    ) -> OscillationParams:
        if sensor_context:
            # Guide candidate search using processed camera/mic measurements
            # while remaining strictly bounded by SafetyCheck downstream.
            mic_hz = float(sensor_context.get("mic_freq_hz", 0.0))
            motion = float(sensor_context.get("motion_level", 0.0))
            brightness = float(sensor_context.get("brightness", 0.5))

            if mic_hz > 0.0:
                base_freq = max(safety.min_freq_hz, min(safety.max_freq_hz, mic_hz))
                freq_hz = self.rng.uniform(
                    max(safety.min_freq_hz, base_freq - 40.0),
                    min(safety.max_freq_hz, base_freq + 40.0),
                )
            else:
                freq_hz = self.rng.uniform(safety.min_freq_hz, safety.max_freq_hz)

            amp_scale = min(0.9, max(0.2, 0.35 + 0.3 * brightness + 0.5 * motion))
            amp = self.rng.uniform(0.1, safety.max_amp * amp_scale)
        else:
            freq_hz = self.rng.uniform(safety.min_freq_hz, safety.max_freq_hz)
            amp = self.rng.uniform(0.1, safety.max_amp * 0.9)

        return OscillationParams(
            freq_hz=freq_hz,
            amp=amp,
            phase_rad=self.rng.uniform(0.0, 6.283185307),
            duration_ms=50.0,
            waveform="sine",
        )

    def generate_batch(
        self,
        safety: SafetyEnvelope,
        n: int = 5,
        sensor_context: Optional[dict] = None,
    ):
        return [self.generate_seed(safety, sensor_context=sensor_context) for _ in range(n)]
