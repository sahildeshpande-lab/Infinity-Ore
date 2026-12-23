"""Waveform synthesis with Nyquist, fade, and peak enforcement."""
import numpy as np
from ..patterns.models import OscillationParams


def synthesize(modes, safety, duration_sec: float = None, fade_sec: float = 0.02):
    sr = safety.sample_rate_hz
    if duration_sec is None:
        duration_sec = (max(m.duration_ms for m in modes) / 1000.0) if modes else 0.0

    n = int(round(sr * duration_sec))
    if n <= 0:
        return np.zeros(0, dtype=float)

    t = np.arange(n) / sr
    wave = np.zeros(n, dtype=float)

    for m in modes:
        if not isinstance(m, OscillationParams):
            raise TypeError("modes must be OscillationParams instances")
        if m.freq_hz >= safety.nyquist_hz:
            raise ValueError(f"Frequency {m.freq_hz} >= Nyquist {safety.nyquist_hz}")
        if m.amp > safety.max_amp:
            raise ValueError(f"Amplitude {m.amp} > max {safety.max_amp}")

        if m.waveform == "sine":
            wave += m.amp * np.cos(2 * np.pi * m.freq_hz * t + m.phase_rad)
        elif m.waveform == "pulse":
            wave += m.amp * np.sign(np.cos(2 * np.pi * m.freq_hz * t + m.phase_rad))
        elif m.waveform == "am":
            carrier = np.cos(2 * np.pi * m.freq_hz * t + m.phase_rad)
            envelope = 1.0 + 0.5 * np.cos(2 * np.pi * 10.0 * t)
            wave += m.amp * carrier * envelope
        elif m.waveform == "fm":
            mod_index, mod_freq = 5.0, 10.0
            wave += m.amp * np.cos(
                2 * np.pi * m.freq_hz * t + m.phase_rad
                + mod_index * np.sin(2 * np.pi * mod_freq * t)
            )
        else:
            raise ValueError(f"Unknown waveform: {m.waveform}")

    # Edge smoothing
    fade = int(round(fade_sec * sr))
    if fade > 0 and n > 2 * fade:
        wave[:fade] *= np.linspace(0.0, 1.0, fade, endpoint=False)
        wave[-fade:] *= np.linspace(1.0, 0.0, fade, endpoint=False)

    # Hard peak ceiling
    peak = float(np.max(np.abs(wave))) if n > 0 else 0.0
    if peak > safety.max_amp:
        wave *= safety.max_amp / peak

    return wave
