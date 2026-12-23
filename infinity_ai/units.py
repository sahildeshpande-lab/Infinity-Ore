"""Unit validation for dimensional consistency."""
import pint

ureg = pint.UnitRegistry()
Q_ = ureg.Quantity


def validate_units(energy_J: float, mass_kg: float, velocity_kmh: float):
    """Return pint quantities. Raises if inputs are not numeric."""
    e = Q_(float(energy_J), ureg.joule)
    m = Q_(float(mass_kg), ureg.kg)
    v = Q_(float(velocity_kmh), ureg.km / ureg.hour)
    return e, m, v
