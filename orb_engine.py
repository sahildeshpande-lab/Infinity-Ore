"""
Infinite a.i. — Project Infinity: Cosmic Library, Vibration Manipulation
& Self-Assembling Orb Engine.
Founder: Mark Schervan
Standard Python only. Outputs transducer_output.wav for the laptop coil/DAC.

Note: In this standalone PDF script, SensorInput.capture() uses random
simulated values and coherence/drift in run() use a hardcoded linear ramp
for demonstration. TransducerBridge.synthesize_wav() produces a real
48 kHz, 1.2 s, 16-bit mono PCM .wav file.
"""

import math
import random
import struct
import wave
from dataclasses import dataclass
from enum import Enum, auto


class State(Enum):
    IDLE = auto()
    SCANNING = auto()
    MANIPULATING_VIBRATION = auto()
    SELF_ASSEMBLING = auto()
    ORB_EMERGED = auto()
    QUARANTINED = auto()


@dataclass
class Pattern:
    x: float
    y: float
    z: float
    planck_N: int
    energy_J: float
    mass_kg: float
    speed_kmh: float
    alpha_deg: float
    beta_deg: float
    coherence: float = 0.0
    drift: float = 1.0

    def key(self):
        return (
            round(self.x, 6), round(self.y, 6), round(self.z, 6),
            self.planck_N,
            round(self.energy_J, 6), round(self.mass_kg, 6),
            round(self.speed_kmh, 6),
            round(self.alpha_deg % 360.0, 3), round(self.beta_deg % 360.0, 3),
        )


class SafetyEnvelope:
    max_amp = 0.85
    min_freq_hz = 50.0
    max_freq_hz = 500.0
    max_audio_freq_hz = 15000.0
    sample_rate_hz = 48000
    max_energy_safe = 50.0
    max_speed_safe = 10000.0


class SensorInput:
    """Processes input data (mic/camera/temp/motion) into pattern bias."""

    def __init__(self, seed=7):
        self.rng = random.Random(seed)

    def capture(self):
        return {
            "mic_rms": self.rng.uniform(0.05, 0.65),
            "dominant_hz": self.rng.uniform(80.0, 420.0),
            "camera_motion": self.rng.uniform(0.0, 1.0),
            "temp_c": self.rng.uniform(22.0, 38.0),
        }


class CosmicLibrary:
    """Sparse procedural Cartesian/Planck-length combination space."""

    def __init__(self, seed=42):
        self.rng = random.Random(seed)
        self._store = {}

    def generate_candidate(self, N=4, sensor_bias=None):
        base_f = sensor_bias["dominant_hz"] if sensor_bias else 150.0
        p = Pattern(
            x=self.rng.uniform(-10.0, 10.0),
            y=self.rng.uniform(-10.0, 10.0),
            z=self.rng.uniform(-10.0, 10.0),
            planck_N=N,
            energy_J=10 ** self.rng.uniform(-4, 1.5),
            mass_kg=10 ** self.rng.uniform(-6, 1),
            speed_kmh=self.rng.uniform(0.0, 50000.0),
            alpha_deg=(base_f + self.rng.uniform(-60, 60)) % 360.0,
            beta_deg=self.rng.uniform(0.0, 360.0),
        )
        self._store[p.key()] = p
        return p

    def scan_entanglement_index(self, target: Pattern, samples=40):
        """Overlap scan across independent variables simultaneously."""
        candidates = [self.generate_candidate(target.planck_N) for _ in range(samples)]
        return max(candidates, key=lambda c: self._resonance(target, c))

    def _resonance(self, a: Pattern, b: Pattern) -> float:
        de = abs(math.log10(a.energy_J + 1e-12) - math.log10(b.energy_J + 1e-12))
        dm = abs(math.log10(a.mass_kg + 1e-12) - math.log10(b.mass_kg + 1e-12))
        ds = abs(a.speed_kmh - b.speed_kmh) / 300000.0
        da = abs(math.cos(math.radians(a.alpha_deg)) - math.cos(math.radians(b.alpha_deg)))
        return 1.0 / (1.0 + de + dm + ds + da)


class InfinityAISafety:
    """Safe / Dangerous / Quarantine categorization over all combinations."""

    def classify(self, p: Pattern, freq_hz: float) -> str:
        if (
            freq_hz >= SafetyEnvelope.max_audio_freq_hz
            or p.energy_J > 1e3
            or p.speed_kmh > 200000.0
        ):
            return "QUARANTINE"
        if (
            p.energy_J > SafetyEnvelope.max_energy_safe
            or p.speed_kmh > SafetyEnvelope.max_speed_safe
            or freq_hz > SafetyEnvelope.max_freq_hz
        ):
            return "DANGEROUS"
        return "SAFE"


class SelfAssemblyEngine:
    def __init__(self):
        self.state = State.IDLE
        self.library = CosmicLibrary()
        self.ai = InfinityAISafety()
        self.input = SensorInput()
        self.quarantine_log = []
        self.human_override = False
        self.events = []

    def log(self, msg):
        self.events.append(msg)
        print(msg)

    def quarantine(self, reason):
        self.state = State.QUARANTINED
        self.quarantine_log.append(reason)
        self.log(f"[QUARANTINE] {reason} -> Safe halt. Explicit reset required.")

    def reset(self):
        if self.human_override:
            self.log("[RESET] Blocked: human override active.")
            return False
        self.state = State.IDLE
        self.log("[RESET] State cleared -> IDLE.")
        return True

    def set_human_override(self, active: bool):
        self.human_override = active
        if active:
            self.quarantine("Human override activated")

    def run(self, max_iterations=12):
        self.state = State.SCANNING
        sensor_data = self.input.capture()
        self.log(f"[Input] Sensor data processed: {sensor_data}")

        current = self.library.generate_candidate(N=4, sensor_bias=sensor_data)

        for step in range(1, max_iterations + 1):
            if self.state == State.QUARANTINED:
                return None, None

            extrapolated = self.library.scan_entanglement_index(current, samples=30)

            self.state = State.MANIPULATING_VIBRATION
            current = Pattern(
                x=(current.x + extrapolated.x) / 2.0,
                y=(current.y + extrapolated.y) / 2.0,
                z=(current.z + extrapolated.z) / 2.0,
                planck_N=min(10, current.planck_N + 1),
                energy_J=(current.energy_J + extrapolated.energy_J) / 2.0,
                mass_kg=(current.mass_kg + extrapolated.mass_kg) / 2.0,
                speed_kmh=(current.speed_kmh + extrapolated.speed_kmh) / 2.0,
                alpha_deg=(current.alpha_deg + extrapolated.alpha_deg) % 360.0,
                beta_deg=(current.beta_deg + extrapolated.beta_deg) % 360.0,
            )

            freq_hz = SafetyEnvelope.min_freq_hz + (current.planck_N * 37.5)
            current.coherence = min(1.0, 0.28 + step * 0.062)
            current.drift = max(0.005, 0.09 - step * 0.008)

            classification = self.ai.classify(current, freq_hz)
            self.log(
                f"Iter {step:02d} | N={current.planck_N} | E={current.energy_J:.4f}J | "
                f"Freq={freq_hz:.2f}Hz | Coherence={current.coherence:.3f} | "
                f"Drift={current.drift:.3f} | Class={classification}"
            )

            if classification == "QUARANTINE":
                self.quarantine("Unsafe pattern classification")
                return None, None
            if classification == "DANGEROUS":
                self.quarantine("Dangerous parameters")
                return None, None

            if current.coherence >= 0.7 and current.drift < 0.05:
                self.state = State.SELF_ASSEMBLING
                self.state = State.ORB_EMERGED
                self.log("[ORB] Correct mathematical sequence found -> orb emerging & stabilized.")
                return current, freq_hz

        return current, freq_hz


class TransducerBridge:
    """
    Translates the mathematically converged vibration sequence into bounded
    PCM/EM output for the laptop DAC / speaker coil.
    """

    def synthesize_wav(
        self,
        pattern: Pattern,
        base_freq_hz: float,
        filename: str = "transducer_output.wav",
        duration_s: float = 3.0,
        mic_freq_hz: float = 0.0,
        camera_motion: float = 0.0,
        brightness: float = 0.0,
        mic_rms: float = 0.0,
    ):
        sr = SafetyEnvelope.sample_rate_hz
        duration_s = max(0.5, min(10.0, float(duration_s)))
        n = int(sr * duration_s)
        samples = []
        fade_n = int(0.02 * sr)

        # Blend live mic pitch (when present) into the safe base frequency
        if mic_freq_hz and mic_freq_hz > 0.0:
            mic_clamped = max(SafetyEnvelope.min_freq_hz, min(SafetyEnvelope.max_freq_hz, float(mic_freq_hz)))
            eff_base_hz = 0.5 * float(base_freq_hz) + 0.5 * mic_clamped
        else:
            eff_base_hz = float(base_freq_hz)

        # Camera motion (0..1) drives pitch sweep step and 2nd harmonic richness
        motion_norm = max(0.0, min(1.0, float(camera_motion) * 4.0))
        step_hz = 12.5 + motion_norm * 60.0
        h2_weight = 0.25 * motion_norm

        # Brightness (0..1) adds subtle 3rd harmonic tone color
        bright_norm = max(0.0, min(1.0, float(brightness)))
        h3_weight = 0.12 * bright_norm

        # Volume follows coherence with a modest live mic RMS lift, hard-capped at max_amp
        rms_boost = min(0.35, max(0.0, float(mic_rms) * 8.0))
        amp = min(SafetyEnvelope.max_amp, max(0.12, pattern.coherence * 0.85 + rms_boost))
        harm_norm = 1.0 + h2_weight + h3_weight

        for i in range(n):
            t = i / sr
            seq_index = min(4, int((t / duration_s) * 5))
            f = min(
                SafetyEnvelope.max_audio_freq_hz,
                max(SafetyEnvelope.min_freq_hz, eff_base_hz + seq_index * step_hz),
            )
            phase = math.radians((pattern.alpha_deg + seq_index * 37.0) % 360.0)
            w = 2.0 * math.pi * f * t + phase

            val = amp * (
                math.sin(w)
                + h2_weight * math.sin(2.0 * w)
                + h3_weight * math.sin(3.0 * w)
            ) / harm_norm

            if i < fade_n:
                val *= i / fade_n
            elif i > n - fade_n:
                val *= (n - i) / fade_n

            val = max(-SafetyEnvelope.max_amp, min(SafetyEnvelope.max_amp, val))
            samples.append(int(val * 32767))

        with wave.open(filename, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(b"".join(struct.pack("<h", s) for s in samples))

        return filename, samples

    def emit(self, pattern: Pattern, base_freq_hz: float, duration_s: float = 3.0):
        if pattern is None or pattern.coherence < 0.7:
            print("[Transducer] Blocked: no converged/safe orb sequence.")
            return None

        filename, samples = self.synthesize_wav(pattern, base_freq_hz, duration_s=duration_s)
        rms = math.sqrt(sum((s / 32767.0) ** 2 for s in samples) / len(samples))
        print(
            f"[Transducer Bridge] Sequence written to {filename} "
            f"({len(samples)} samples @ {SafetyEnvelope.sample_rate_hz} Hz, {duration_s:.2f}s)"
        )
        print(f"[Transducer Bridge] Output ready for laptop coil/DAC. RMS={rms:.4f}")
        return filename


if __name__ == "__main__":
    print("=== INFINITE A.I. — VIBRATION MANIPULATION & SELF-ASSEMBLING ORB ===")
    engine = SelfAssemblyEngine()
    orb, freq = engine.run(max_iterations=12)

    print("\n--- Transducer Translation ---")
    bridge = TransducerBridge()
    bridge.emit(orb, freq if freq else 100.0)
    print(f"\nFinal State: {engine.state.name}")
