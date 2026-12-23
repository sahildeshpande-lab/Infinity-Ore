"""Canonical decimal and angle formatting to prevent duplicates."""
from decimal import Decimal, ROUND_HALF_EVEN

_DEC_PRECISION = 8


def canonical_decimal(value, precision: int = _DEC_PRECISION) -> str:
    """Canonical string; 0.4999... and 0.5000... collapse to same key."""
    d = Decimal(str(value)).normalize()
    quant = Decimal(1).scaleb(-precision)
    d = d.quantize(quant, rounding=ROUND_HALF_EVEN)
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    if s in ("", "-"):
        s = "0"
    return s


def canonical_angle(deg: float) -> str:
    """Canonical angle in [0, 360), 6 decimal places."""
    v = float(deg) % 360.0
    d = Decimal(str(v)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_EVEN)
    return format(d, "f")
