from infinity_ai.patterns.models import OscillationParams, SafetyEnvelope
from infinity_ai.intelligence.safety_check import SafetyCheck
from infinity_ai.core.engine import Engine, State
from infinity_ai.hardware.em_driver import CalibratedEMDriver


def test_nyquist_violation():
    ok, errors = SafetyCheck().validate(
        OscillationParams(freq_hz=25000.0, amp=0.5), SafetyEnvelope()
    )
    assert not ok and any("nyquist" in e.lower() for e in errors)


def test_amplitude_violation():
    ok, _ = SafetyCheck().validate(
        OscillationParams(freq_hz=100.0, amp=1.0), SafetyEnvelope()
    )
    assert not ok


def test_engine_quarantine():
    e = Engine(); e.state = State.RUNNING
    e.quarantine("test")
    assert e.state == State.QUARANTINED and e.events[0]["kind"] == "quarantine"


def test_engine_reset():
    e = Engine(); e.state = State.RUNNING
    e.quarantine("test"); e.reset()
    assert e.state == State.RUNNING


def test_driver_current_limit():
    d = CalibratedEMDriver(safety=SafetyEnvelope())
    try:
        d.set_current(2.0); assert False
    except ValueError:
        pass


def test_driver_thermal_limit():
    d = CalibratedEMDriver(safety=SafetyEnvelope())
    d.update_temperature(65.0)
    assert d.is_halted


def test_driver_human_override():
    d = CalibratedEMDriver(safety=SafetyEnvelope())
    d.set_human_override(True)
    assert d.is_halted
    try:
        d.reset(); assert False
    except RuntimeError:
        pass
