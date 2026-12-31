"""Fasada: jedno wywołanie ładuje cały katalog z danymi do rejestru."""
from pathlib import Path

from .registry import AuctionRegistry, LotFactory
from .sources import CsvSaleListReader, SaleListReader, read_all


class AuctionApp:
    def __init__(self, reader: SaleListReader | None = None, workers: int = 8) -> None:
        self.reader = reader or CsvSaleListReader()
        self.workers = workers

    def load(self, data_dir: Path) -> AuctionRegistry:
        paths = sorted(data_dir.glob("*.csv"))
        if not paths:
            raise FileNotFoundError(f"Brak plików CSV w {data_dir}")
        # Pliki czytamy równolegle (I/O). Obiekty budujemy w jednym wątku:
        # rejestr jest współdzielony, a tak nie potrzebujemy blokad.
        sale_lists = read_all(paths, self.reader, self.workers)
        registry = AuctionRegistry()
        factory = LotFactory(registry)
        for sale in sale_lists:
            factory.add_sale_list(sale)
        return registry
