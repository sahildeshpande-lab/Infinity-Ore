"""System bootstrap and wiring."""
from .engine import Engine
from ..db.schema import CartesianDB
from ..patterns.models import SafetyEnvelope
from ..patterns.genesis import GenesisEngine
from ..intelligence.mathematical_engine import MathematicalEngine
from ..intelligence.safety_check import SafetyCheck
from ..intelligence.infinity_ai import InfinityAI
from ..hardware.em_driver import CalibratedEMDriver
from ..hardware.sensors import SensorInterface
from ..telemetry.logger import TelemetryLogger


def create_system(db=None, safety=None, logger=None):
    db = db or CartesianDB()
    safety = safety or SafetyEnvelope()
    logger = logger or TelemetryLogger()
    return {
        "db": db,
        "safety": safety,
        "logger": logger,
        "engine": Engine(),
        "genesis": GenesisEngine(),
        "math_engine": MathematicalEngine(),
        "safety_check": SafetyCheck(),
        "infinity_ai": InfinityAI(MathematicalEngine(), SafetyCheck()),
        "driver": CalibratedEMDriver(safety=safety),
        "sensors": SensorInterface(simulated=True),
    }
