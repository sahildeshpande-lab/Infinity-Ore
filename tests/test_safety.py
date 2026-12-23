from infinity_ai.patterns.models import OscillationParams, SafetyEnvelope
from infinity_ai.intelligence.safety_check import SafetyCheck


def test_valid_params():
    ok, errors = SafetyCheck().validate(
        OscillationParams(freq_hz=100.0, amp=0.5), SafetyEnvelope()
    )
    assert ok, f"Errors: {errors}"


def test_freq_below_min():
    ok, errors = SafetyCheck().validate(
        OscillationParams(freq_hz=10.0, amp=0.5), SafetyEnvelope()
    )
    assert not ok and any("min" in e for e in errors)


def test_freq_above_max():
    ok, errors = SafetyCheck().validate(
        OscillationParams(freq_hz=1000.0, amp=0.5), SafetyEnvelope()
    )
    assert not ok and any("max" in e for e in errors)


def test_amp_above_max():
    ok, errors = SafetyCheck().validate(
        OscillationParams(freq_hz=100.0, amp=1.0), SafetyEnvelope()
    )
    assert not ok and any("amp" in e for e in errors)
