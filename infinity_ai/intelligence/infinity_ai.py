"""Decision layer. Returns an approved action token only."""
from .mathematical_engine import MathematicalEngine
from .safety_check import SafetyCheck


class InfinityAI:
    def __init__(self, math_engine: MathematicalEngine, safety_check: SafetyCheck):
        self.math = math_engine
        self.check = safety_check

    def decide(self, candidates, safety):
        approved = []
        for c in candidates:
            ok, _errors = self.check.validate(c, safety)
            if ok:
                approved.append(c)
        if not approved:
            return None, "no_approved_candidates"
        return self.math.choose_best(approved, safety), "ok"
