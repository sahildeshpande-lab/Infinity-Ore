from infinity_ai.units import validate_units


def test_validate_units():
    e, m, v = validate_units(100.0, 2.0, 36.0)
    assert e.magnitude == 100.0 and m.magnitude == 2.0 and v.magnitude == 36.0


def test_validate_units_raises():
    try:
        validate_units("bad", 1.0, 1.0)
        assert False
    except (ValueError, TypeError):
        pass
