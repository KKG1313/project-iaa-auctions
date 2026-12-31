from datetime import datetime, timezone

import pytest

from auctions.parsing import (clean, parse_iaa_datetime, parse_miles, parse_model_year,
                              parse_money, year_from_filename)


@pytest.mark.parametrize("raw, expected", [("  E  ", "E"), (" ", None), ("", None), (None, None)])
def test_clean(raw, expected):
    assert clean(raw) == expected


@pytest.mark.parametrize("raw, expected", [("$2,200 USD", 2200), ("$25 USD", 25), ("", None)])
def test_parse_money(raw, expected):
    assert parse_money(raw) == expected


@pytest.mark.parametrize("raw, expected", [("155,445 mi", 155445), ("1 mi", 1), ("", None)])
def test_parse_miles(raw, expected):
    assert parse_miles(raw) == expected


@pytest.mark.parametrize("raw, expected", [("2018", 2018), ("15", 2015), ("91", 1991)])
def test_parse_model_year(raw, expected):
    assert parse_model_year(raw, current_year=2026) == expected


def test_year_from_filename():
    assert year_from_filename("Sales_List_12092025 (3).csv") == 2025


def test_year_from_filename_without_date():
    with pytest.raises(ValueError):
        year_from_filename("dane.csv")


def test_datetime_is_converted_to_utc():
    assert parse_iaa_datetime("Tue Dec 09, 8:30am CST", 2025) == datetime(2025, 12, 9, 14, 30, tzinfo=timezone.utc)


def test_datetime_without_minutes():
    assert parse_iaa_datetime("Tue Jul 09, 1am CDT", 2024) == datetime(2024, 7, 9, 6, 0, tzinfo=timezone.utc)


def test_datetime_year_is_corrected_by_weekday():
    # Plik pobrany 31 grudnia 2025, aukcja 2 stycznia 2026 (piątek)
    assert parse_iaa_datetime("Fri Jan 02, 9:30am CST", 2025).year == 2026


def test_datetime_with_impossible_weekday():
    with pytest.raises(ValueError):
        parse_iaa_datetime("Sun Dec 09, 8:30am CST", 2025)  # 9.12 w latach 2024-2026 to pon., wt., śr.
