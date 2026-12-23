from infinity_ai.db.canonical import canonical_decimal, canonical_angle


def test_canonical_decimal_collapse():
    assert canonical_decimal(0.5) == canonical_decimal(0.5000)
    assert canonical_decimal(0.499999999) == canonical_decimal(0.5)


def test_canonical_angle():
    assert canonical_angle(0) == "0.000000"
    assert canonical_angle(360) == "0.000000"
    assert canonical_angle(-90) == "270.000000"
    assert canonical_angle(450) == "90.000000"
