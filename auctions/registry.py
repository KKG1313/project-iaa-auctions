"""Kolekcja wszystkich obiektów i fabryka, która je buduje z wierszy CSV.

AuctionRegistry przechowuje każdy oddział i sprzedawcę dokładnie raz
(słowniki po nazwie), więc dwie aukcje w New Castle wskazują na ten sam
obiekt Branch. Iterowanie po rejestrze zwraca loty (wzorzec Iterator).

LotFactory (wzorzec Factory) zna format wiersza i tworzy z niego obiekty.
Modele nie wiedzą nic o CSV, a rejestr nie wie nic o parsowaniu (SRP).
"""
from collections.abc import Callable, Iterator
from datetime import date

from .enums import (AirBags, DriveLine, FuelType, LossType, Region, SellerType,
                    StartCode, Transmission, VehicleType)
from .models import Auction, Branch, Lot, Seller, Vehicle
from .parsing import (clean, parse_iaa_datetime, parse_miles, parse_model_year,
                      parse_money, parse_yes_no, required)
from .sources import Row, SaleList


class AuctionRegistry:
    def __init__(self) -> None:
        self.branches: dict[str, Branch] = {}
        self.sellers: dict[str, Seller] = {}
        self.auctions: list[Auction] = []
        self.lots: dict[int, Lot] = {}

    def __iter__(self) -> Iterator[Lot]:
        yield from self.lots.values()

    def __len__(self) -> int:
        return len(self.lots)

    def branch(self, name: str, region: Region) -> Branch:
        if name not in self.branches:
            self.branches[name] = Branch(name, region)
        return self.branches[name]

    def seller(self, name: str, kind: SellerType) -> Seller:
        if name not in self.sellers:
            self.sellers[name] = Seller(name, kind)
        return self.sellers[name]

    def add_auction(self, auction: Auction) -> None:
        self.auctions.append(auction)
        auction.branch.auctions.append(auction)

    def add_lot(self, lot: Lot) -> None:
        if lot.stock_number in self.lots:
            raise ValueError(f"Lot {lot.stock_number} już istnieje")
        self.lots[lot.stock_number] = lot
        lot.auction.lots.append(lot)
        if lot.seller:
            lot.seller.lots.append(lot)

    def by_vin(self, vin: str) -> Lot | None:
        return next((lot for lot in self if lot.vehicle.vin == vin.upper()), None)

    def where(self, predicate: Callable[[Lot], bool]) -> list[Lot]:
        return [lot for lot in self if predicate(lot)]


class LotFactory:
    def __init__(self, registry: AuctionRegistry, today: date | None = None) -> None:
        self.registry = registry
        self.current_year = (today or date.today()).year

    def add_sale_list(self, sale: SaleList) -> Auction | None:
        if not sale.rows:
            return None
        first = sale.rows[0]
        branch = self.registry.branch(first["Branch Name"], Region(first["Region"]))
        auction = Auction(branch, parse_iaa_datetime(first["Auction Date"], sale.year_hint), sale.name)
        self.registry.add_auction(auction)
        for row in sale.rows:
            self.registry.add_lot(self.lot(row, auction, sale.year_hint))
        return auction

    def lot(self, row: Row, auction: Auction, year_hint: int) -> Lot:
        r = {key: clean(value) for key, value in row.items()}
        seller = self.registry.seller(r["Seller"], SellerType(required(r, "Seller Type"))) if r["Seller"] else None
        return Lot(
            stock_number=int(required(r, "Stock Number")),
            auction=auction,
            vehicle=self.vehicle(r),
            seller=seller,
            current_bid=parse_money(r["Current Bid"]),
            acv=parse_money(r["ACV"]),
            title=r["Title/Sale Document"],
            primary_damage=r["Primary Damage"],
            secondary_damage=r["Secondary Damage"],
            loss_type=LossType.parse(r["Loss Type"]),
            odometer_mi=parse_miles(r["Odometer"]),
            odometer_status=r["ODO Status"],
            start_code=StartCode.parse(r["Start Code"]),
            air_bags=AirBags.parse(r["Air Bags"]),
            has_key=r["Key"] == "Key Available",
            public=parse_yes_no(r["Public"]),
            offsite=parse_yes_no(r["Offsite"]),
            market=r["Market"],
            in_inventory_since=parse_iaa_datetime(required(r, "New Inventory Time"), year_hint),
            location=(r["Lane"], r["Run"], r["Aisle"], r["Stall"]),
        )

    def vehicle(self, r: dict[str, str | None]) -> Vehicle:
        kind, *tags = (r["Vehicle Type"] or "").split(",")
        return Vehicle(
            vin=r["Vin#"].upper() if r["Vin#"] else None,
            year=parse_model_year(required(r, "Year"), self.current_year),
            make=required(r, "Make"),
            model=required(r, "Model"),
            series=r["Series Name"],
            type=VehicleType(kind),
            tags=frozenset(tags),
            body_style=r["Body Style"],
            engine=r["Engine"],
            cylinders=r["Cylinders"],
            fuel=FuelType.parse(r["Fuel Type"]),
            drive_line=DriveLine.parse(r["Drive Line Type"]),
            transmission=Transmission.parse(r["Transmission Type"]),
            exterior_color=r["Exterior Color"],
            interior_color=r["Interior Color"],
            country_of_origin=r["Country of Origin"],
        )
