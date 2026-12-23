"""Coherence and stability metrics."""
import numpy as np


def compute_coherence(intended: np.ndarray, observed: np.ndarray) -> float:
    if len(intended) != len(observed):
        raise ValueError("Waveforms must have same length")
    if len(intended) == 0:
        return 0.0
    a = np.abs(np.fft.rfft(intended))
    b = np.abs(np.fft.rfft(observed))
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom > 1e-12 else 0.0


def compute_drift(intended: np.ndarray, observed: np.ndarray) -> float:
    a = float(np.sqrt(np.mean(intended ** 2))) + 1e-12
    b = float(np.sqrt(np.mean(observed ** 2))) + 1e-12
    return float(abs(b - a) / a)
