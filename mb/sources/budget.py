"""Spend tracking shared by all paid sources during one report run. Thread-safe."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Budget:
    cap_usd: float
    spent_usd: float = 0.0
    reserved_usd: float = 0.0
    lines: list[dict] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @property
    def remaining(self) -> float:
        return max(0.0, self.cap_usd - self.spent_usd - self.reserved_usd)

    def require(self, needed_usd: float) -> float:
        """Reserve up to `needed_usd` for one call and return the amount it may spend.

        Raises BudgetExceeded when nothing is left. Release the reservation with add(..., reserved=amount).
        """
        with self._lock:
            if self.remaining <= 0.005:
                raise BudgetExceeded(f"Spend cap ${self.cap_usd:.2f} reached (spent ${self.spent_usd:.2f})")
            amount = min(needed_usd, self.remaining)
            self.reserved_usd += amount
            return amount

    def add(self, provider: str, op: str, cost_usd: float, reserved: float = 0.0, **meta) -> None:
        with self._lock:
            self.reserved_usd = max(0.0, self.reserved_usd - reserved)
            self.spent_usd += cost_usd
            self.lines.append({"provider": provider, "op": op, "cost_usd": round(cost_usd, 5), **meta})
