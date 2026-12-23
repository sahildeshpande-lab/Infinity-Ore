"""
No-UI CLI Demo for orb_engine.py (Cosmic Library + 3-Class Safety + Transducer WAV).

Runs 3 scenarios in order:
  1. Raw PDF run (shows QUARANTINE safe halt + blocked transducer output).
  2. Reset + safe-candidate filtering (reaches convergence and writes transducer_output.wav).
  3. Human override (shows quarantine and blocked reset while override is active).

Note:
  - Uses orb_engine.py directly. SensorInput is simulated (random values),
    and coherence/drift in orb_engine.py are hardcoded linear ramps.
  - transducer_output.wav is a real, standard 48 kHz mono 16-bit PCM audio file
    (peak-limited to 0.85 with 20 ms fade-in/out). It does not drive custom EM
    hardware or create a physical orb.
"""

import os
import wave

from orb_engine import (
    Pattern,
    SafetyEnvelope,
    SelfAssemblyEngine,
    State,
    TransducerBridge,
)


def _banner(title: str) -> None:
    print("\n" + "=" * 68)
    print(title)
    print("=" * 68)


def demo_raw_quarantine() -> None:
    _banner("DEMO 1 — Raw PDF orb_engine.py Run (Default Seed = 42)")
    engine = SelfAssemblyEngine()
    orb, freq = engine.run(max_iterations=12)
    bridge = TransducerBridge()
    out = bridge.emit(orb, freq if freq else 100.0)
    print(f"Final State: {engine.state.name} | WAV written: {out is not None}")


def demo_safe_run_and_wav(filename: str = "transducer_output.wav") -> None:
    _banner("DEMO 2 — Safe-Filtered Run -> Real 48 kHz WAV Output")
    engine = SelfAssemblyEngine()
    bridge = TransducerBridge()

    # Step 1: Simulated sensor input
    engine.state = State.SCANNING
    sensor_data = engine.input.capture()
    engine.log(f"[Input] Sensor data (simulated): {sensor_data}")

    # Pick an initial safe seed from the sparse CosmicLibrary
    rejected = {"DANGEROUS": 0, "QUARANTINE": 0}
    current = None
    for _ in range(100):
        cand = engine.library.generate_candidate(N=4, sensor_bias=sensor_data)
        test_freq = SafetyEnvelope.min_freq_hz + (cand.planck_N * 37.5)
        cls = engine.ai.classify(cand, test_freq)
        if cls == "SAFE":
            current = cand
            break
        rejected[cls] += 1

    if current is None:
        engine.quarantine("Could not find a SAFE seed pattern.")
        return

    # Step 2: Iterate with overlap scan + 3-class safety check
    freq_hz = SafetyEnvelope.min_freq_hz + (current.planck_N * 37.5)
    for step in range(1, 13):
        extrapolated = engine.library.scan_entanglement_index(current, samples=30)
        engine.state = State.MANIPULATING_VIBRATION

        candidate = Pattern(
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
        test_freq = SafetyEnvelope.min_freq_hz + (candidate.planck_N * 37.5)
        cls = engine.ai.classify(candidate, test_freq)

        if cls != "SAFE":
            rejected[cls] += 1
            engine.log(
                f"Iter {step:02d} | Skipped {cls} candidate "
                f"(E={candidate.energy_J:.2f}J, v={candidate.speed_kmh:.0f}km/h)"
            )
            # Re-center using a lower-speed safe neighbor so the demo proceeds
            candidate.speed_kmh = min(candidate.speed_kmh, SafetyEnvelope.max_speed_safe * 0.5)
            candidate.energy_J = min(candidate.energy_J, SafetyEnvelope.max_energy_safe * 0.5)
            cls = engine.ai.classify(candidate, test_freq)

        current = candidate
        freq_hz = test_freq
        # Note: same hardcoded convergence formula from orb_engine.py
        current.coherence = min(1.0, 0.28 + step * 0.062)
        current.drift = max(0.005, 0.09 - step * 0.008)

        engine.log(
            f"Iter {step:02d} | N={current.planck_N} | E={current.energy_J:.4f}J | "
            f"v={current.speed_kmh:.0f}km/h | Freq={freq_hz:.2f}Hz | "
            f"Coh={current.coherence:.3f} | Drift={current.drift:.3f} | Class={cls}"
        )

        if current.coherence >= 0.7 and current.drift < 0.05:
            engine.state = State.SELF_ASSEMBLING
            engine.state = State.ORB_EMERGED
            engine.log("[DONE] Target thresholds met (coherence >= 0.70, drift < 0.05).")
            break

    # Step 3: Write bounded 48 kHz WAV via TransducerBridge
    out = bridge.emit(current, freq_hz)
    if out and os.path.exists(out):
        with wave.open(out, "r") as wf:
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            nf = wf.getnframes()
        size_bytes = os.path.getsize(out)
        print(
            f"WAV verified: {out} | {size_bytes} bytes | "
            f"{nf / sr:.2f}s | {sr} Hz | {ch} ch | {sw * 8}-bit PCM"
        )
    print(
        f"Sparse Library entries stored: {len(engine.library._store)} | "
        f"Filtered unsafe candidates: {rejected} | Final State: {engine.state.name}"
    )


def demo_human_override() -> None:
    _banner("DEMO 3 — Human Override & Explicit Reset")
    engine = SelfAssemblyEngine()
    engine.set_human_override(True)
    ok_while_override = engine.reset()
    print(f"Reset allowed while override active? {ok_while_override} | State: {engine.state.name}")
    engine.set_human_override(False)
    ok_after_clear = engine.reset()
    print(f"Reset allowed after clearing override? {ok_after_clear} | State: {engine.state.name}")


if __name__ == "__main__":
    demo_raw_quarantine()
    demo_safe_run_and_wav()
    demo_human_override()
    print("\n" + "=" * 68)
    print("Demo complete. To play the generated audio, open transducer_output.wav.")
    print("=" * 68)
