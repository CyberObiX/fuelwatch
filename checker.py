"""FuelWatch — core logic for finding fuel by station.

Given an area and/or a fuel type, this module searches a built-in
list of fictional filling stations and returns the matching stations
ranked best-first: in stock before low stock before out of stock,
shorter queue before longer queue, and cheaper before dearer when
everything else is equal. Each result carries a plain-language
verdict ("Go now", "Short queue", "Out of stock — skip", ...).

What it does NOT do: it never contacts any real station, depot or
price source — there is no public live feed of Nigerian filling
station stock, prices or queues. Every station, price, availability
and queue length below is fictional DEMO data, invented so the
search, ranking and verdict logic can be demonstrated and tested.
It cannot tell you whether a real station has fuel. Always check
with the station before driving there.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Fuel types
# ---------------------------------------------------------------------------

# Canonical codes and the names people use for them.
FUEL_TYPES = {
    "PMS": "Petrol (PMS)",
    "AGO": "Diesel (AGO)",
    "DPK": "Kerosene (DPK)",
}

# Accepted spellings / aliases, all lower-cased, mapped to canonical code.
FUEL_ALIASES = {
    "pms": "PMS",
    "petrol": "PMS",
    "premium motor spirit": "PMS",
    "ago": "AGO",
    "diesel": "AGO",
    "dpk": "DPK",
    "kerosene": "DPK",
    "kero": "DPK",
}


def normalise_fuel_type(value: str | None) -> str | None:
    """Return the canonical fuel code (PMS / AGO / DPK) or None.

    Accepts codes and common names, case-insensitively ("pms",
    "Petrol", "DIESEL", ...). Returns None for a blank value (meaning
    "any fuel") and for an unknown value — an unknown fuel type is
    never silently treated as a real one.
    """
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    if not cleaned:
        return None
    return FUEL_ALIASES.get(cleaned)


def normalise_area(value: str | None) -> str | None:
    """Return a tidied area name, or None for a blank value."""
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


# ---------------------------------------------------------------------------
# Availability and queues
# ---------------------------------------------------------------------------

AVAILABILITY_LABELS = {
    "in_stock": "In stock",
    "low": "Low stock",
    "out_of_stock": "Out of stock",
}

# Ranking order: in stock first, low stock next, out of stock last.
AVAILABILITY_RANK = {"in_stock": 0, "low": 1, "out_of_stock": 2}

QUEUE_LABELS = {
    "none": "No queue",
    "short": "Short queue",
    "long": "Long queue",
}

# Ranking order: no queue first, short queue next, long queue last.
QUEUE_RANK = {"none": 0, "short": 1, "long": 2}


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class FuelInfo:
    """Price, availability and queue for one fuel type at one station."""

    price_per_litre: int  # naira per litre (fictional DEMO price)
    availability: str  # "in_stock" | "low" | "out_of_stock"
    queue: str  # "none" | "short" | "long"
    queue_minutes: int  # estimated wait in minutes (fictional DEMO estimate)


@dataclass
class Station:
    """One fictional filling station in the DEMO list."""

    name: str  # invented name only — never a real brand (DEMO data)
    area: str
    fuels: dict[str, FuelInfo] = field(default_factory=dict)


@dataclass
class StationResult:
    """One station + fuel type, ranked and with a verdict."""

    station: str
    area: str
    fuel_type: str
    fuel_label: str
    price_per_litre: int | None
    availability: str
    availability_label: str
    queue: str
    queue_label: str
    queue_minutes: int
    verdict: str
    demo: bool = True


# ---------------------------------------------------------------------------
# DEMO station list (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional stations for demonstration only. ***
# Every name below was invented for this project. No real station
# brand, company or organisation is named anywhere in this file.
# Prices, availability and queue lengths are invented too, so the
# search and ranking logic can be demonstrated and tested without
# claiming any real station has fuel at any price.
DEMO_STATIONS: list[Station] = [
    Station(
        name="Unity Fuels (DEMO)",
        area="Keffi",
        fuels={
            "PMS": FuelInfo(price_per_litre=965, availability="in_stock",
                            queue="short", queue_minutes=10),
            "AGO": FuelInfo(price_per_litre=1180, availability="in_stock",
                            queue="none", queue_minutes=0),
        },
    ),
    Station(
        name="Sunrise Energy Point (DEMO)",
        area="Keffi",
        fuels={
            "PMS": FuelInfo(price_per_litre=940, availability="low",
                            queue="short", queue_minutes=15),
            "DPK": FuelInfo(price_per_litre=1420, availability="in_stock",
                            queue="none", queue_minutes=0),
        },
    ),
    Station(
        name="Capital Gate Fuels (DEMO)",
        area="Abuja",
        fuels={
            "PMS": FuelInfo(price_per_litre=990, availability="in_stock",
                            queue="none", queue_minutes=0),
            "AGO": FuelInfo(price_per_litre=1250, availability="low",
                            queue="short", queue_minutes=20),
            "DPK": FuelInfo(price_per_litre=1380, availability="in_stock",
                            queue="short", queue_minutes=5),
        },
    ),
    Station(
        name="Green Horizon Fuels (DEMO)",
        area="Abuja",
        fuels={
            "PMS": FuelInfo(price_per_litre=1010, availability="out_of_stock",
                            queue="long", queue_minutes=90),
            "AGO": FuelInfo(price_per_litre=1210, availability="in_stock",
                            queue="long", queue_minutes=45),
        },
    ),
    Station(
        name="Highland Fuels (DEMO)",
        area="Lafia",
        fuels={
            "PMS": FuelInfo(price_per_litre=950, availability="in_stock",
                            queue="long", queue_minutes=40),
            "AGO": FuelInfo(price_per_litre=1150, availability="in_stock",
                            queue="short", queue_minutes=10),
        },
    ),
    Station(
        name="Riverbend Energy (DEMO)",
        area="Lafia",
        fuels={
            "PMS": FuelInfo(price_per_litre=975, availability="low",
                            queue="none", queue_minutes=0),
            "DPK": FuelInfo(price_per_litre=1450, availability="low",
                            queue="short", queue_minutes=15),
        },
    ),
    Station(
        name="Benue Valley Fuels (DEMO)",
        area="Makurdi",
        fuels={
            "PMS": FuelInfo(price_per_litre=930, availability="in_stock",
                            queue="none", queue_minutes=0),
            "AGO": FuelInfo(price_per_litre=1120, availability="out_of_stock",
                            queue="none", queue_minutes=0),
        },
    ),
    Station(
        name="Palm Grove Fuels (DEMO)",
        area="Makurdi",
        fuels={
            "PMS": FuelInfo(price_per_litre=985, availability="out_of_stock",
                            queue="long", queue_minutes=75),
            "DPK": FuelInfo(price_per_litre=1400, availability="in_stock",
                            queue="short", queue_minutes=10),
        },
    ),
    Station(
        name="Harmony Fuels (DEMO)",
        area="Nasarawa",
        fuels={
            "PMS": FuelInfo(price_per_litre=955, availability="in_stock",
                            queue="short", queue_minutes=5),
            "AGO": FuelInfo(price_per_litre=1190, availability="low",
                            queue="long", queue_minutes=35),
        },
    ),
    Station(
        name="Golden Mile Energy (DEMO)",
        area="Nasarawa",
        fuels={
            "PMS": FuelInfo(price_per_litre=1000, availability="low",
                            queue="long", queue_minutes=50),
            "AGO": FuelInfo(price_per_litre=1230, availability="in_stock",
                            queue="none", queue_minutes=0),
            "DPK": FuelInfo(price_per_litre=1470, availability="out_of_stock",
                            queue="none", queue_minutes=0),
        },
    ),
]


def list_areas() -> list[str]:
    """Areas covered by the DEMO station list, in first-seen order."""
    areas: list[str] = []
    for station in DEMO_STATIONS:
        if station.area not in areas:
            areas.append(station.area)
    return areas


def list_fuel_types() -> list[str]:
    """Canonical fuel codes covered by the DEMO station list."""
    return sorted(FUEL_TYPES)


def get_price(station: Station, fuel_type: str) -> int | None:
    """Price per litre for a fuel type at a station, or None if not stocked."""
    info = station.fuels.get(fuel_type)
    return info.price_per_litre if info is not None else None


# ---------------------------------------------------------------------------
# Verdict
# ---------------------------------------------------------------------------


def verdict_for(availability: str, queue: str) -> str:
    """Plain-language verdict for one availability + queue combination."""
    if availability == "out_of_stock":
        return "Out of stock — skip"
    if availability == "low":
        if queue == "long":
            return "Low stock, long queue — only if you must"
        if queue == "short":
            return "Low stock — hurry, short queue"
        return "Low stock — go now before it runs out"
    # in_stock
    if queue == "none":
        return "Go now — in stock, no queue"
    if queue == "short":
        return "Short queue — worth going"
    return "In stock but long queue — expect a wait"


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


def find_stations(
    area: str | None = None,
    fuel_type: str | None = None,
) -> list[StationResult]:
    """Find DEMO stations matching an area and/or fuel type.

    Returns one result per station × fuel type stocked, ranked
    best-first: available before out of stock, shorter queue before
    longer queue, cheaper before dearer when all else is equal.

    ``area`` matches case-insensitively; ``fuel_type`` accepts codes
    and common names ("PMS", "petrol", "AGO", "diesel", "DPK",
    "kerosene"). A blank value means "any". An unknown area or an
    unknown fuel type matches nothing — an empty list, never a guess.
    """
    area_clean = normalise_area(area)
    fuel_clean = normalise_fuel_type(fuel_type)
    if fuel_type is not None and str(fuel_type).strip() and fuel_clean is None:
        return []  # unknown fuel type: no match, never a guess

    results: list[StationResult] = []
    for station in DEMO_STATIONS:
        if area_clean and station.area.lower() != area_clean.lower():
            continue
        for code, info in station.fuels.items():
            if fuel_clean and code != fuel_clean:
                continue
            results.append(StationResult(
                station=station.name,
                area=station.area,
                fuel_type=code,
                fuel_label=FUEL_TYPES[code],
                price_per_litre=info.price_per_litre,
                availability=info.availability,
                availability_label=AVAILABILITY_LABELS[info.availability],
                queue=info.queue,
                queue_label=QUEUE_LABELS[info.queue],
                queue_minutes=info.queue_minutes,
                verdict=verdict_for(info.availability, info.queue),
            ))

    results.sort(key=lambda r: (
        AVAILABILITY_RANK[r.availability],
        QUEUE_RANK[r.queue],
        r.price_per_litre if r.price_per_litre is not None else 10**9,
    ))
    return results
