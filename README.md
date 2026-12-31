# Aukcje IAA: wczytanie danych do kolekcji obiektów

Projekt zaliczeniowy z przedmiotu- Zaawansowane programowanie w Pythonie.

## Uruchomienie

```bash
pip install -r requirements.txt
python main.py
python -m pytest -v
```

## Diagram klas

```mermaid
classDiagram
    direction LR
    class Branch {
        name: str
        region: Region
        auctions: list~Auction~
        lots() list~Lot~
    }
    class Auction {
        branch: Branch
        starts_at: datetime  (UTC)
        source_file: str
        lots: list~Lot~
        local_start() datetime
    }
    class Lot {
        stock_number: int
        auction: Auction
        vehicle: Vehicle
        seller: Seller | None
        current_bid: int | None
        acv: int | None
        start_code: StartCode | None
        loss_type: LossType | None
        in_inventory_since: datetime
        bid_to_acv() float | None
    }
    class Vehicle {
        <<frozen>>
        vin: str | None
        year: int
        make: str
        model: str
        type: VehicleType
        fuel: FuelType | None
        drive_line: DriveLine | None
        transmission: Transmission | None
    }
    class Seller {
        name: str
        type: SellerType
        lots: list~Lot~
    }
    class AuctionRegistry {
        branches: dict~str, Branch~
        sellers: dict~str, Seller~
        auctions: list~Auction~
        lots: dict~int, Lot~
        __iter__() Iterator~Lot~
        by_vin(vin) Lot | None
        where(predicate) list~Lot~
    }
    class LotFactory {
        add_sale_list(SaleList) Auction | None
    }
    class SaleListReader {
        <<Protocol>>
        read(path) SaleList
    }
    class CsvSaleListReader
    class AuctionApp {
        load(data_dir) AuctionRegistry
    }
    class Report {
        <<Protocol>>
        rows(registry) list
    }

    Branch "1" --> "*" Auction
    Auction "1" --> "*" Lot
    Lot "*" --> "1" Vehicle
    Lot "*" --> "0..1" Seller
    AuctionRegistry o-- Branch
    AuctionRegistry o-- Seller
    AuctionRegistry o-- Lot
    LotFactory --> AuctionRegistry : wypełnia
    CsvSaleListReader ..|> SaleListReader
    AuctionApp --> SaleListReader
    AuctionApp --> LotFactory
    Report ..> AuctionRegistry
```
