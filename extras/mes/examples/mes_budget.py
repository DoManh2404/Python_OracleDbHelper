"""Offline pool sizing worksheet. Use logical destinations, never credentials or DSNs."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

type Scenario = Literal["normal", "peak", "overlap"]
SCENARIOS: tuple[Scenario, ...] = ("normal", "peak", "overlap")


def _counts(*values: int) -> None:
    if any(type(n) is not int or n < 0 for n in values):
        raise ValueError("Use nonnegative integer counts")


@dataclass(frozen=True)
class Allocation:
    """DBA ceiling inclusive of other workloads and protected reserve."""

    limit: int
    other: int
    reserve: int

    def __post_init__(self) -> None:
        _counts(self.limit, self.other, self.reserve)

    @property
    def available(self) -> int:
        """Return slots available for this application."""
        return self.limit - self.other - self.reserve


@dataclass(frozen=True)
class PoolPlan:
    """One actual pool per process. Overlap includes both old and new processes."""

    group: str
    alias: str
    destination: str
    minimum: int
    maximum: int
    normal: int
    peak: int
    overlap: int

    def __post_init__(self) -> None:
        _counts(self.minimum, self.maximum, self.normal, self.peak, self.overlap)
        if not self.maximum or self.minimum > self.maximum:
            raise ValueError("Invalid pool bounds")
        if not all(label.strip() for label in (self.group, self.alias, self.destination)):
            raise ValueError("Missing pool identity")


@dataclass(frozen=True)
class Budget:
    """Total sessions if all planned pools open, with headroom at maximum use."""

    initial: int
    maximum: int
    headroom: int


def worksheet(
    allocations: Mapping[str, Allocation], pools: Iterable[PoolPlan]
) -> dict[tuple[str, Scenario], Budget]:
    """Group every alias by destination and flag excess demand with negative headroom."""
    rows = tuple(pools)
    if len({(p.group, p.alias) for p in rows}) != len(rows):
        raise ValueError("Duplicate process group and alias")
    if any(p.destination not in allocations for p in rows):
        raise ValueError("Missing database allocation")
    result = {}
    for destination, allocation in allocations.items():
        matching = [p for p in rows if p.destination == destination]
        for case in SCENARIOS:
            initial = sum(p.minimum * getattr(p, case) for p in matching)
            maximum = sum(p.maximum * getattr(p, case) for p in matching)
            result[destination, case] = Budget(initial, maximum, allocation.available - maximum)
    return result
