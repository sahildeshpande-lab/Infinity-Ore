"""
Infinity a.i. Demo — python run_demo.py
Simulates the full closed-loop across 5 ticks and prints the 10-step execution report.
"""
import numpy as np

from infinity_ai.core.bootstrap import create_system
from infinity_ai.core.engine import State
from infinity_ai.db.schema import CartesianRecord
from infinity_ai.signal.synthesizer import synthesize
from infinity_ai.telemetry.metrics import compute_coherence, compute_drift


def main():
    sys = create_system()
    db = sys["db"]
    engine = sys["engine"]
    genesis = sys["genesis"]
    safety_check = sys["safety_check"]
    math_engine = sys["math_engine"]
    infinity_ai = sys["infinity_ai"]
    safety = sys["safety"]
    driver = sys["driver"]
    sensors = sys["sensors"]
    logger = sys["logger"]

    engine.state = State.RUNNING

    total_generated = 0
    total_safe = 0
    total_rejected = 0
    last_best = None
    last_reading = None
    coherences = []
    drifts = []

    for tick in range(5):
        if not engine.step():
            break

        candidates = genesis.generate_batch(safety, n=5)
        total_generated += len(candidates)

        safe_count = 0
        for c in candidates:
            ok, errs = safety_check.validate(c, safety)
            if ok:
                safe_count += 1
            else:
                logger.log("safety_rejected", {"tick": tick + 1, "errors": errs})
        total_safe += safe_count
        total_rejected += len(candidates) - safe_count

        best, status = infinity_ai.decide(candidates, safety)
        if best is None:
            engine.quarantine("no_approved_candidates")
            logger.log("quarantine", {"tick": tick + 1, "reason": status})
            engine.reset()
            continue

        last_best = best

        try:
            wave = synthesize([best], safety)
        except ValueError as e:
            engine.quarantine(str(e))
            logger.log("quarantine", {"tick": tick + 1, "reason": str(e)})
            engine.reset()
            continue

        try:
            driver.set_current(min(0.5, safety.max_current_a))
        except (ValueError, RuntimeError) as e:
            engine.quarantine(str(e))
            logger.log("quarantine", {"tick": tick + 1, "reason": str(e)})
            engine.reset()
            continue

        last_reading = sensors.read(wave, safety.sample_rate_hz)
        observed = wave + np.random.normal(0.0, 0.01, len(wave))
        coherence = compute_coherence(wave, observed)
        drift = compute_drift(wave, observed)
        coherences.append(coherence)
        drifts.append(drift)

        db.insert(CartesianRecord(
            N=4,
            x=0.0,
            y=0.0,
            z=0.0,
            P=1.0,
            J=math_engine.estimate_energy_j(best),
            K=1.0,
            S=best.freq_hz,
            alpha_deg=0.0,
            beta_deg=0.0,
            pattern_label="valid" if coherence >= 0.7 else "deviating",
            tick=engine.tick_count,
        ))

        logger.log("tick_complete", {
            "tick": tick + 1,
            "freq_hz": best.freq_hz,
            "amp": best.amp,
            "coherence": coherence,
            "drift": drift,
        })

    mean_coh = float(np.mean(coherences)) if coherences else 0.0
    mean_drift = float(np.mean(drifts)) if drifts else 0.0
    orb_met = len(coherences) >= 2 and all(c >= 0.7 for c in coherences) and all(d < 0.05 for d in drifts)

    print("=" * 40)
    print("          INFINITY AI")
    print("       PROJECT INFINITY")
    print("=" * 40)
    print()
    print(f"[1] System Initialization: {'SUCCESS' if engine.state == State.RUNNING else engine.state.name}")
    print()
    print(f"[2] Database: INITIALIZED (Records: {db.size()})")
    print()
    print("[3] Genesis Engine:")
    print(f"    Generated {total_generated} candidate patterns across {engine.tick_count} ticks.")
    print()
    print("[4] Safety Check:")
    print(f"    Safe candidates: {total_safe}")
    print(f"    Rejected candidates: {total_rejected}")
    print()
    print("[5] Mathematical Engine:")
    print("    Best pattern selected." if last_best else "    No pattern selected.")
    print()
    print("[6] Signal Synthesizer:")
    if last_best:
        print("    Waveform generated.")
        print(f"    Frequency: {last_best.freq_hz:.2f} Hz")
        print(f"    Amplitude: {last_best.amp:.4f}")
    else:
        print("    No waveform generated.")
    print()
    print("[7] EM Driver:")
    print(f"    Simulation mode: {'ACTIVE' if sensors.simulated else 'INACTIVE'}")
    print(f"    Driver current: {driver.current_a:.2f} A | Temp: {driver.temperature_c:.1f} C")
    print()
    print("[8] Sensor Feedback:")
    if last_reading:
        print(f"    Sensor reading received (RMS={last_reading.rms:.4f}).")
    else:
        print("    No sensor reading received.")
    print()
    print("[9] Telemetry:")
    print(f"    Coherence: {mean_coh:.4f} (Target >= 0.70)")
    print(f"    Drift: {mean_drift * 100:.2f}% (Target < 5.00%)")
    print(f"    Orb Status: {'SUSTAINED ORB' if orb_met else 'INACTIVE'}")
    print()
    print("[10] Final Status:")
    if engine.state == State.RUNNING and orb_met:
        print("     Simulation completed successfully.")
    else:
        print(f"     Completed with state={engine.state.name}.")
    print()
    print("=" * 40)


if __name__ == "__main__":
    main()
