"""Zamiana napisów z CSV na właściwe typy Pythona.

Małe, czyste funkcje bez stanu, dzięki czemu łatwo je przetestować.
"""
from datetime import datetime, timedelta, timezone

# IAA podaje godziny w czasie centralnym USA (CST/CDT) także dla oddziałów
# ze strefy wschodniej (np. Atlanta, Providence). "CEDT / CEST" to błąd
# w eksporcie (wrzesień, więc czas letni): traktujemy go jak CDT.
UTC_OFFSETS: dict[str, int] = {"CST": -6, "CDT": -5, "CEDT / CEST": -5}
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
WEEKDAYS = "Mon Tue Wed Thu Fri Sat Sun".split()


def clean(raw: str | None) -> str | None:
    """Usuwa spacje z brzegów; pusta komórka (również " ") to None."""
    return (raw or "").strip() or None


def required(row: dict[str, str | None], column: str) -> str:
    """Wartość obowiązkowej kolumny; brak to błąd danych, a nie None."""
    if (value := row.get(column)) is None:
        raise ValueError(f"Brak wartości w kolumnie {column!r}")
    return value


def parse_money(raw: str | None) -> int | None:
    """'$2,200 USD' -> 2200"""
    text = clean(raw)
    return int(text.removeprefix("$").removesuffix(" USD").replace(",", "")) if text else None


def parse_miles(raw: str | None) -> int | None:
    """'155,445 mi' -> 155445"""
    text = clean(raw)
    return int(text.removesuffix(" mi").replace(",", "")) if text else None


def parse_yes_no(raw: str | None) -> bool:
    return clean(raw) == "YES"


def parse_model_year(raw: str, current_year: int) -> int:
    """Rocznik bywa dwucyfrowy: '15' -> 2015, '91' -> 1991."""
    year = int(raw)
    if year >= 100:
        return year
    return 2000 + year if year <= current_year % 100 + 1 else 1900 + year


def year_from_filename(name: str) -> int:
    """'Sales_List_12092025 (3).csv' -> 2025 (format MMDDRRRR)."""
    digits = name.removeprefix("Sales_List_")[:8]
    if not name.startswith("Sales_List_") or len(digits) != 8 or not digits.isdigit():
        raise ValueError(f"Nazwa pliku bez daty: {name!r}")
    return int(digits[4:])


def parse_iaa_datetime(raw: str, year_hint: int) -> datetime:
    """'Tue Dec 09, 8:30am CST' (lub '1am CDT', bez minut) -> datetime w UTC.

    W danych brakuje roku. Bierzemy rok z nazwy pliku i sprawdzamy go dniem
    tygodnia; jeśli się nie zgadza (np. przełom roku), próbujemy sąsiednich lat.
    """
    try:
        date_part, time_part = (clean(raw) or "").split(", ")  # 'Tue Dec 09', '8:30am CST'
        weekday, month_name, day = date_part.split()            # 'Tue', 'Dec', '09'
        clock, zone_name = time_part.split(" ", 1)              # '8:30am', 'CST'
        if clock[-2:] not in ("am", "pm"):
            raise ValueError(clock)
        hours, _, minutes = clock[:-2].partition(":")           # '8', ':', '30' (bez minut: '1', '', '')
        hour = int(hours) % 12 + (12 if clock.endswith("pm") else 0)
        minute = int(minutes or 0)
        month, zone = MONTHS[month_name], timezone(timedelta(hours=UTC_OFFSETS[zone_name]))
    except (ValueError, KeyError) as error:
        raise ValueError(f"Nieznany format daty: {raw!r}") from error

    for year in (year_hint, year_hint + 1, year_hint - 1):
        try:
            local = datetime(year, month, int(day), hour, minute, tzinfo=zone)
        except ValueError:  # np. 29 lutego w roku nieprzestępnym
            continue
        if WEEKDAYS[local.weekday()] == weekday:
            return local.astimezone(timezone.utc)
    raise ValueError(f"Dzień tygodnia nie pasuje do daty w okolicy roku {year_hint}: {raw!r}")
