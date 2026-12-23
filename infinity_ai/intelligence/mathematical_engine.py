"""Scoring and constrained choice."""
from ..patterns.models import OscillationParams, SafetyEnvelope


class MathematicalEngine:
    def __init__(self, energy_lambda: float = 0.01, risk_lambda: float = 1.0):
        self.energy_lambda = energy_lambda
        self.risk_lambda = risk_lambda

    def estimate_energy_j(self, p: OscillationParams) -> float:
        return 0.5 * (p.amp ** 2) * (p.duration_ms / 1000.0)

    def risk_score(self, p: OscillationParams, safety: SafetyEnvelope) -> float:
        risk = 0.0
        if p.freq_hz < safety.min_freq_hz or p.freq_hz > safety.max_freq_hz:
            risk += 10.0
        if p.amp > safety.max_amp:
            risk += 10.0
        if p.freq_hz >= safety.nyquist_hz:
            risk += 100.0
        if p.amp < 0.0:
            risk += 10.0
        return risk

    def score(self, p, safety, utility: float = 1.0) -> float:
        return (
            utility
            - self.energy_lambda * self.estimate_energy_j(p)
            - self.risk_lambda * self.risk_score(p, safety)
        )

    def choose_best(self, candidates, safety):
        scored = [(self.score(c, safety), c) for c in candidates]
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[0][1] if scored else None
