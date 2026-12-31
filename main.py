"""Uruchomienie: python main.py [katalog_z_danymi]"""
import sys
from pathlib import Path
from time import perf_counter

from auctions import AuctionApp, AuctionRegistry
from auctions.reports import AuctionsOverview, BidToAcvByDamage, Report, TopMakes


def print_report(report: Report, registry: AuctionRegistry) -> None:
    print(f"\n{report.title}")
    for label, value in report.rows(registry):
        print(f"  {label:<55} {value:>10}")


def main() -> None:
    data_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    for workers in (1, 8):
        start = perf_counter()
        registry = AuctionApp(workers=workers).load(data_dir)
        print(f"Wczytanie ({workers} wątk.): {perf_counter() - start:.3f} s")

    print(f"\n{len(registry.auctions)} aukcji, {len(registry.branches)} oddziałów, "
          f"{len(registry.sellers)} sprzedawców, {len(registry)} lotów")

    for report in (AuctionsOverview(), TopMakes(), BidToAcvByDamage()):
        print_report(report, registry)

    lot = registry.by_vin("2GNAXJEV0J6290203")
    if lot:
        print(f"\nPrzykład nawigacji po obiektach: {lot.vehicle} -> aukcja w {lot.auction.branch.name} "
              f"({lot.auction.branch.region}) -> sprzedawca: {lot.seller.name if lot.seller else 'brak'}")


if __name__ == "__main__":
    main()
