from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from auctions import AuctionApp
from auctions.enums import FuelType, StartCode, VehicleType
from auctions.models import Vehicle
from auctions.registry import AuctionRegistry, LotFactory
from auctions.sources import CsvSaleListReader, SaleList, read_all

HEADER = ("Auction Date,Branch Name,Stock Number,Year,Make,Model,Series Name,Current Bid,"
          "Title/Sale Document,Public,Primary Damage,Secondary Damage,Loss Type,New Inventory Time,"
          "Timed Auction,Vehicle Type,Vehicle Subtype,Odometer,ODO Status,Start Code,Air Bags,Key,"
          "Exterior Color,Interior Color,Engine,Fuel Type,Cylinders,Vin#,{market},Transmission Type,"
          "Seller,Drive Line Type,Body Style,Country of Origin,Offsite,Lane,Run,Aisle,Stall,"
          "Seller Type,ACV,Region")
ROW = ('"Tue Dec 09, 8:30am CST",New Castle,{stock},2018,CHEVROLET,EQUINOX,LT,"$2,200 USD",Salvage,'
       'YES,Front End,All Over,Collision,"Tue Dec 09, 1:13am CST",NO,"SUVs,Fleet Vehicles",,'
       '"155,445 mi",,Run & Drive,Intact Airbags,Key Available,White,,1.5L,Gasoline,4 Cyl,{vin},'
       'IAA United States,Automatic,State Farm,Front Wheel Drive,Sport Utility,Canada,NO,A,20,'
       '"E  ",2,Insurance,"$11,000 USD",East')


def write_csv(path: Path, market: str, stocks: list[int], vin: str = "2GNAXJEV0J6290203") -> Path:
    lines = [HEADER.format(market=market)] + [ROW.format(stock=s, vin=vin) for s in stocks]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    write_csv(tmp_path / "Sales_List_12082025 (1).csv", "Market", [1, 2])
    write_csv(tmp_path / "Sales_List_12082025 (2).csv", "Country", [3])
    return tmp_path


def test_lot_fields_are_parsed(data_dir):
    lot = AuctionApp().load(data_dir).lots[1]
    assert lot.current_bid == 2200
    assert lot.bid_to_acv == pytest.approx(0.2)
    assert lot.start_code is StartCode.RUN_AND_DRIVE
    assert lot.vehicle.fuel is FuelType.GASOLINE
    assert lot.vehicle.tags == {"Fleet Vehicles"}
    assert lot.location == ("A", "20", "E", "2")


def test_branch_and_seller_are_shared(data_dir):
    registry = AuctionApp().load(data_dir)
    assert len(registry.auctions) == 2
    assert len(registry.branches) == 1
    branch = registry.branches["New Castle"]
    assert all(a.branch is branch for a in registry.auctions)
    assert len(branch.lots) == 3
    assert len(registry.sellers["State Farm"].lots) == 3


def test_relations_work_both_ways(data_dir):
    registry = AuctionApp().load(data_dir)
    for lot in registry:
        assert lot in lot.auction.lots


def test_country_column_is_adapted_to_market(data_dir):
    sale = CsvSaleListReader().read(data_dir / "Sales_List_12082025 (2).csv")
    assert "Market" in sale.rows[0] and "Country" not in sale.rows[0]


def test_duplicate_stock_number_is_rejected(tmp_path):
    sale = CsvSaleListReader().read(write_csv(tmp_path / "Sales_List_12082025.csv", "Market", [7, 7]))
    with pytest.raises(ValueError):
        LotFactory(AuctionRegistry(), today=date(2026, 1, 1)).add_sale_list(sale)


def test_invalid_vin_is_rejected(tmp_path):
    sale = CsvSaleListReader().read(write_csv(tmp_path / "Sales_List_12082025.csv", "Market", [1], vin="ZŁY-VIN"))
    with pytest.raises(ValueError):
        LotFactory(AuctionRegistry()).add_sale_list(sale)


def test_empty_sale_list_is_skipped():
    assert LotFactory(AuctionRegistry()).add_sale_list(SaleList("x.csv", 2025, [])) is None


def test_read_all_keeps_file_order(tmp_path):
    paths = [write_csv(tmp_path / f"Sales_List_1208202{i}.csv", "Market", [i]) for i in range(5)]
    sales = read_all(paths, CsvSaleListReader(), workers=3)
    assert [sale.name for sale in sales] == [path.name for path in paths]


def test_read_all_passes_errors_from_threads(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_all([tmp_path / "Sales_List_12082025.csv"], CsvSaleListReader())


def test_vehicle_types_are_validated_by_pydantic():
    with pytest.raises(ValidationError):
        Vehicle("ABC12345", "rok 2018", "FORD", "F150", None, VehicleType.PICKUP_TRUCKS,  # type: ignore[arg-type]
                frozenset(), None, None, None, None, None, None, None, None, None)
