"""Zamknięte zbiory wartości występujące w plikach IAA.

Wartości enumów są dokładnie takie, jak w CSV, więc konwersja to po prostu
``StartCode("Run & Drive")``. Nieznana wartość rzuca ValueError, czyli nowy,
niespodziewany wariant w danych od razu wychodzi na jaw.
"""
from enum import StrEnum
from typing import Self


class CsvEnum(StrEnum):
    """Wspólna baza: pusta komórka oznacza brak wartości (None)."""

    @classmethod
    def parse(cls, raw: str | None) -> Self | None:
        return cls(raw) if raw else None


class Region(CsvEnum):
    EAST = "East"
    CENTRAL = "Central"
    WEST = "West"


class SellerType(CsvEnum):
    INSURANCE = "Insurance"
    NON_INSURANCE = "Non-Insurance"


class VehicleType(CsvEnum):
    AUTOMOBILES = "Automobiles"
    SUVS = "SUVs"
    VANS = "Vans"
    PICKUP_TRUCKS = "Pick-up Trucks"
    HEAVY_DUTY_TRUCKS = "Heavy Duty Trucks"
    MOTORCYCLES = "Motorcycles"
    CLASSICS = "Classics"
    RECREATIONAL = "Recreational/ Miscellaneous"
    TRAILERS = "Trailers"
    BUSES = "Buses"


class FuelType(CsvEnum):
    GASOLINE = "Gasoline"
    DIESEL = "Diesel"
    FLEXIBLE = "Flexible Fuel"
    HYBRID = "Hybrid"
    ELECTRIC = "Electric"
    OTHER = "Other"


class DriveLine(CsvEnum):
    FWD = "Front Wheel Drive"
    RWD = "Rear Wheel Drive"
    AWD = "All-Wheel Drive"
    FOUR_WD = "Four Wheel Drive"
    FOUR_BY_TWO = "4X2 Drive"


class Transmission(CsvEnum):
    AUTOMATIC = "Automatic"
    MANUAL = "Manual"
    UNKNOWN = "Unknown"


class StartCode(CsvEnum):
    RUN_AND_DRIVE = "Run & Drive"
    STARTS = "Starts"
    STATIONARY = "Stationary"


class LossType(CsvEnum):
    COLLISION = "Collision"
    WATER = "Water"
    FIRE = "Fire"
    THEFT = "Theft"
    OTHER = "Other"


class AirBags(CsvEnum):
    INTACT = "Intact Airbags"
    DEPLOYED = "Deployed Airbags"
