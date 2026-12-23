"""Hard safety gate. No direct hardware access allowed downstream."""
from ..patterns.models import OscillationParams, SafetyEnvelope


class SafetyCheck:
    def validate(self, p: OscillationParams, safety: SafetyEnvelope):
        errors = []
        if p.freq_hz < safety.min_freq_hz:
            errors.append(f"freq {p.freq_hz} < min {safety.min_freq_hz}")
        if p.freq_hz > safety.max_freq_hz:
            errors.append(f"freq {p.freq_hz} > max {safety.max_freq_hz}")
        if p.freq_hz >= safety.nyquist_hz:
            errors.append(f"freq {p.freq_hz} >= nyquist {safety.nyquist_hz}")
        if p.amp > safety.max_amp:
            errors.append(f"amp {p.amp} > max {safety.max_amp}")
        if p.amp < 0:
            errors.append("negative amp")
        if p.duration_ms <= 0:
            errors.append("non-positive duration")
        return (len(errors) == 0, errors)
