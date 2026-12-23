import numpy as np

from infinity_ai.core.bootstrap import create_system
from infinity_ai.core.engine import Engine, State
from infinity_ai.db.schema import CartesianRecord
from infinity_ai.hardware.em_driver import CalibratedEMDriver
from infinity_ai.hardware.sensors import SensorConfig, SensorInterface
from infinity_ai.patterns.models import SafetyEnvelope
from infinity_ai.signal.synthesizer import synthesize
from infinity_ai.telemetry.metrics import compute_coherence, compute_drift


def test_normal_execution():
    sys = create_system()
    engine = sys["engine"]
    engine.state = State.RUNNING
    assert engine.step() is True

    candidates = sys["genesis"].generate_batch(sys["safety"], n=5)
    best, status = sys["infinity_ai"].decide(candidates, sys["safety"])
    assert status == "ok" and best is not None

    wave = synthesize([best], sys["safety"])
    assert len(wave) == 2400

    sys["driver"].set_current(0.5)
    assert sys["driver"].current_a == 0.5

    reading = sys["sensors"].read(wave, sys["safety"].sample_rate_hz)
    assert reading.coherence >= 0.7
    assert reading.drift < 0.05

    coherence = compute_coherence(wave, wave)
    drift = compute_drift(wave, wave)
    assert coherence >= 0.99 and drift < 0.01

    rec = CartesianRecord(
        N=4, x=0.0, y=0.0, z=0.0, P=1.0, J=0.01, K=1.0,
        S=best.freq_hz, alpha_deg=0.0, beta_deg=0.0, tick=engine.tick_count,
    )
    assert sys["db"].insert(rec) is True
    assert sys["db"].insert(rec) is False  # sparse deduplication


def test_sensor_failure():
    cfg = SensorConfig(device_name="NON_EXISTENT_MIC_DEVICE_XYZ")
    s = SensorInterface(simulated=False, config=cfg)
    try:
        s.read(np.zeros(100))
        assert False, "Expected RuntimeError for missing hardware mic"
    except RuntimeError:
        pass


def test_emergency_halt():
    drv = CalibratedEMDriver(safety=SafetyEnvelope())
    drv.set_current(0.5)
    drv.emergency_halt("Manual emergency stop")
    assert drv.is_halted is True
    assert drv.current_a == 0.0

    eng = Engine()
    eng.state = State.RUNNING
    eng.halt("Emergency shutdown")
    assert eng.state == State.HALTED
    assert eng.step() is False


def test_genesis_sensor_context_and_release():
    from infinity_ai.patterns.genesis import GenesisEngine
    from infinity_ai.intelligence.safety_check import SafetyCheck

    safety = SafetyEnvelope()
    g = GenesisEngine(seed=7)
    ctx = {"mic_freq_hz": 220.0, "mic_rms": 0.05, "brightness": 0.6, "motion_level": 0.02}
    batch = g.generate_batch(safety, n=5, sensor_context=ctx)
    assert len(batch) == 5
    sc = SafetyCheck()
    for p in batch:
        ok, _ = sc.validate(p, safety)
        assert ok

    s = SensorInterface(simulated=True)
    s.release_hardware()
    assert s._cap is None
