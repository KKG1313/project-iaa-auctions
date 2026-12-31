"""Zestawienia z rejestru (wzorzec Strategy).

Każdy raport to osobna klasa z tą samą metodą ``rows``. Nowy raport to
nowa klasa; istniejącego kodu nie trzeba zmieniać (Open/Closed).
"""
from collections import Counter, defaultdict
from statistics import median
from typing import Protocol

from .registry import AuctionRegistry


class Report(Protocol):
    title: str

    def rows(self, registry: AuctionRegistry) -> list[tuple[str, str]]: ...


class AuctionsOverview:
    title = "Aukcje (czas lokalny tego komputera)"

    def rows(self, registry: AuctionRegistry) -> list[tuple[str, str]]:
        return [(f"{a.local_start():%Y-%m-%d %H:%M} {a.branch.name}", f"{len(a.lots)} lotów")
                for a in sorted(registry.auctions, key=lambda a: a.starts_at)]


class TopMakes:
    title = "Najczęstsze marki"

    def __init__(self, limit: int = 5) -> None:
        self.limit = limit

    def rows(self, registry: AuctionRegistry) -> list[tuple[str, str]]:
        counts = Counter(lot.vehicle.make for lot in registry)
        return [(make, str(n)) for make, n in counts.most_common(self.limit)]


class BidToAcvByDamage:
    title = "Mediana oferty jako % wartości rynkowej, wg uszkodzenia (min. 20 lotów)"

    def rows(self, registry: AuctionRegistry) -> list[tuple[str, str]]:
        ratios: defaultdict[str, list[float]] = defaultdict(list)
        for lot in registry:
            if lot.primary_damage and (ratio := lot.bid_to_acv) is not None:
                ratios[lot.primary_damage].append(ratio)
        result = sorted(((median(v), k, len(v)) for k, v in ratios.items() if len(v) >= 20), reverse=True)
        return [(f"{damage} (n={n})", f"{m:.1%}") for m, damage, n in result]
