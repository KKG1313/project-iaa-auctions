"""Wczytywanie plików z dysku.

Wzorzec Adapter: różne wersje eksportu IAA (kolumna "Country" w starszych
plikach, "Market" w nowszych) sprowadzamy do jednego formatu, zanim dane
trafią dalej. Reszta programu nie wie, że takie różnice istnieją.

Współbieżność: czytanie plików to operacje I/O, więc używamy wątków
(threading.Thread). GIL nie przeszkadza, bo wątek czekający na dysk
oddaje procesor innym. Wątki komunikują się przez queue.Queue, której
put() i get() są atomowe, więc nie potrzebujemy własnych blokad.
"""
import csv
from dataclasses import dataclass
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from typing import Protocol

from .parsing import year_from_filename

type Row = dict[str, str]

COLUMN_ALIASES: dict[str, str] = {"Country": "Market"}


@dataclass(frozen=True)
class SaleList:
    """Zawartość jednego pliku: jedna aukcja w jednym oddziale."""
    name: str
    year_hint: int
    rows: list[Row]


class SaleListReader(Protocol):
    def read(self, path: Path) -> SaleList: ...


class CsvSaleListReader:
    """Adapter z pliku CSV IAA na ujednolicony SaleList."""

    def read(self, path: Path) -> SaleList:
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = [{COLUMN_ALIASES.get(k, k): v for k, v in row.items()} for row in csv.DictReader(file)]
        return SaleList(path.name, year_from_filename(path.name), rows)


def read_all(paths: list[Path], reader: SaleListReader, workers: int = 8) -> list[SaleList]:
    """Czyta wiele plików równolegle; kolejność wyników = kolejność ścieżek."""
    tasks: Queue[tuple[int, Path]] = Queue()
    results: Queue[tuple[int, SaleList | Exception]] = Queue()
    for task in enumerate(paths):
        tasks.put(task)

    def worker() -> None:
        while True:
            try:
                index, path = tasks.get_nowait()
            except Empty:       # kolejka pusta: wątek kończy pracę
                return
            try:
                results.put((index, reader.read(path)))
            except Exception as error:  # błąd z wątku przekazujemy do wątku głównego
                results.put((index, error))

    threads = [Thread(target=worker) for _ in range(min(workers, len(paths)))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    done = sorted((results.get() for _ in paths), key=lambda item: item[0])
    for _, result in done:
        if isinstance(result, Exception):
            raise result
    return [result for _, result in done if isinstance(result, SaleList)]
