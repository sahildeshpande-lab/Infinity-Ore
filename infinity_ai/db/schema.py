"""Sparse Cartesian database."""
from dataclasses import dataclass
from .canonical import canonical_decimal, canonical_angle


@dataclass(frozen=True)
class CartesianRecord:
    N: int
    x: float
    y: float
    z: float
    P: float
    J: float
    K: float
    S: float
    alpha_deg: float
    beta_deg: float
    pattern_label: str = "valid"
    tick: int = 0

    def key(self):
        return (
            self.N,
            canonical_decimal(self.x), canonical_decimal(self.y), canonical_decimal(self.z),
            canonical_decimal(self.P), canonical_decimal(self.J),
            canonical_decimal(self.K), canonical_decimal(self.S),
            canonical_angle(self.alpha_deg), canonical_angle(self.beta_deg),
        )


class CartesianDB:
    """Sparse on-demand store. Never materialize W_N^9."""

    def __init__(self):
        self._store: dict = {}

    def insert(self, rec: CartesianRecord) -> bool:
        k = rec.key()
        if k in self._store:
            return False
        self._store[k] = rec
        return True

    def size(self) -> int:
        return len(self._store)

    def query_by_label(self, label: str):
        return [r for r in self._store.values() if r.pattern_label == label]

    def all_records(self):
        return list(self._store.values())
