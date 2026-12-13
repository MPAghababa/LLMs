"""Exhaustive feasibility check and a two-dimensional Pareto sweep."""
from dataclasses import dataclass
from itertools import groupby
from typing import Iterable

KITCHEN = ("Fa", "TA", "Gd", "Ex")


@dataclass(frozen=True)
class Sale:
    id: int
    price: int
    area: int
    beds: int
    kitchen: str
    condition: str
    year: int


@dataclass(frozen=True)
class Brief:
    budget: int = 200_000
    area: int = 2_000
    beds: int = 3
    kitchen: str = "Ex"
    normal: bool = False

    def __post_init__(self):
        for number in (self.budget, self.area, self.beds):
            if type(number) is not int or number < 0:
                raise ValueError("Criteria must be nonnegative integers.")
        if self.kitchen not in KITCHEN or type(self.normal) is not bool:
            raise ValueError("Invalid kitchen grade or sale filter.")


@dataclass(frozen=True)
class Edit:
    dollars: int
    sqft: int
    ids: tuple[int, ...]


@dataclass(frozen=True)
class Result:
    eligible: int
    matches: tuple[Sale, ...]
    alternatives: tuple[Edit, ...]


def search(sales: Iterable[Sale], brief: Brief) -> Result:
    """Preserve bedroom, kitchen and condition constraints under every edit."""
    pool = [s for s in sales
            if s.beds >= brief.beds
            and KITCHEN.index(s.kitchen) >= KITCHEN.index(brief.kitchen)
            and (not brief.normal or s.condition == "Normal")]
    matches = sorted((s for s in pool if s.price <= brief.budget and s.area >= brief.area),
                     key=lambda s: (s.price, -s.area, s.id))
    if matches:
        return Result(len(pool), tuple(matches), ())
    changes = sorted((max(0, s.price-brief.budget), max(0, brief.area-s.area), s.id)
                     for s in pool)
    # At equal budget increments the smallest area reduction is visited first.
    # A point survives exactly when it improves the running minimum.
    best_area = float("inf")
    frontier = []
    for (dollars, sqft), tied in groupby(changes, key=lambda v: v[:2]):
        if sqft < best_area:
            frontier.append(Edit(dollars, sqft, tuple(row[2] for row in tied)))
            best_area = sqft
    return Result(len(pool), (), tuple(frontier))
