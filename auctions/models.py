"""Model danych: oddziały, sprzedawcy, aukcje, pojazdy i loty (pozycje na aukcji).

Relacje:
    Branch 1 ──< Auction 1 ──< Lot >── 1 Vehicle
                                │
                     Seller 1 ──┘ (opcjonalnie)

Klasy z tożsamością (Branch, Seller, Auction, Lot) mają ``eq=False``:
porównujemy je jak obiekty (``is``), a nie pole po polu. Dzięki temu można je
trzymać w zbiorach i słownikach, a porównanie nie zapętla się na referencjach
w obie strony (aukcja zna oddział, oddział zna swoje aukcje). Listy
"wsteczne" mają ``repr=False`` z tego samego powodu.

Vehicle to obiekt-wartość: niezmienny (frozen) i walidowany przez pydantic.
Pydantic sprawdza typy pól (np. czy rok to int, a paliwo to FuelType),
a __post_init__ dodatkowe reguły: format VIN i zakres rocznika.
"""
from dataclasses import dataclass, field
from datetime import datetime

from pydantic.dataclasses import dataclass as pydantic_dataclass

from .enums import (AirBags, DriveLine, FuelType, LossType, Region, SellerType,
                    StartCode, Transmission, VehicleType)

@pydantic_dataclass(frozen=True)
class Vehicle:
    vin: str | None
    year: int
    make: str
    model: str
    series: str | None
    type: VehicleType
    tags: frozenset[str]              # np. {"Fleet Vehicles"}
    body_style: str | None
    engine: str | None
    cylinders: str | None
    fuel: FuelType | None
    drive_line: DriveLine | None
    transmission: Transmission | None
    exterior_color: str | None
    interior_color: str | None
    country_of_origin: str | None

    def __post_init__(self) -> None:
        if not 1900 <= self.year <= 2100:
            raise ValueError(f"Nieprawidłowy rocznik: {self.year}")
        if self.vin is not None and not (
            5 <= len(self.vin) <= 17 and self.vin.isascii() and self.vin.isalnum() and self.vin == self.vin.upper()
        ):
            raise ValueError(f"Nieprawidłowy VIN: {self.vin!r}")

    def __str__(self) -> str:
        return f"{self.year} {self.make} {self.model}"


@dataclass(eq=False)
class Branch:
    name: str
    region: Region
    auctions: list["Auction"] = field(default_factory=list, repr=False)

    @property
    def lots(self) -> list["Lot"]:
        return [lot for auction in self.auctions for lot in auction.lots]


@dataclass(eq=False)
class Seller:
    name: str
    type: SellerType
    lots: list["Lot"] = field(default_factory=list, repr=False)


@dataclass(eq=False)
class Auction:
    branch: Branch
    starts_at: datetime               # zawsze w UTC
    source_file: str
    lots: list["Lot"] = field(default_factory=list, repr=False)

    def local_start(self) -> datetime:
        """Czas rozpoczęcia w strefie komputera, na którym uruchamiamy program."""
        return self.starts_at.astimezone()


@dataclass(eq=False)
class Lot:
    stock_number: int
    auction: Auction = field(repr=False)
    vehicle: Vehicle
    seller: Seller | None
    current_bid: int | None
    acv: int | None                   # Actual Cash Value: szacowana wartość rynkowa
    title: str | None
    primary_damage: str | None
    secondary_damage: str | None
    loss_type: LossType | None
    odometer_mi: int | None
    odometer_status: str | None
    start_code: StartCode | None
    air_bags: AirBags | None
    has_key: bool
    public: bool
    offsite: bool
    market: str | None
    in_inventory_since: datetime      # w UTC
    location: tuple[str | None, ...]  # (lane, run, aisle, stall)

    @property
    def bid_to_acv(self) -> float | None:
        """Jaką część wartości rynkowej stanowi aktualna oferta."""
        return self.current_bid / self.acv if self.current_bid is not None and self.acv else None
