"""Command-line interface for FuelWatch.

Usage:
    python cli.py --example
    python cli.py --area Keffi --fuel PMS
    python cli.py --fuel diesel
    python cli.py --area Abuja
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

All stations, prices, availability and queue lengths are fictional
DEMO data. This tool cannot tell you whether a real station has
fuel — always check with the station before driving there.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    FUEL_TYPES,
    StationResult,
    find_stations,
    list_areas,
    normalise_fuel_type,
)

DEMO_WARNING = (
    "DEMO DATA: every station, price, availability and queue length "
    "shown here is fictional, invented for demonstration. This tool "
    "has no live fuel data and cannot tell you whether a real station "
    "has fuel. Always check with the station before driving there."
)


def _print_results(results: list[StationResult],
                   area: str | None, fuel_type: str | None) -> None:
    print(f"\n{DEMO_WARNING}")
    if area or fuel_type:
        criteria = []
        if area:
            criteria.append(f"area: {area}")
        if fuel_type:
            criteria.append(f"fuel: {fuel_type}")
        print(f"Search: {', '.join(criteria)}")
    if not results:
        print("\nNo stations found (DEMO data).")
        print("Try another area or fuel type — covered areas are: "
              + ", ".join(list_areas()) + ".")
        print("Fuel types: " + ", ".join(
            f"{code} ({label})" for code, label in FUEL_TYPES.items()) + ".")
        return
    print(f"\n{len(results)} result(s), best first:")
    print("=" * 64)
    for i, result in enumerate(results, 1):
        queue_text = (
            "no queue" if result.queue_minutes == 0
            else f"~{result.queue_minutes} min wait"
        )
        print(f"{i}. {result.station} — {result.area}")
        print(f"   {result.fuel_label}: ₦{result.price_per_litre:,}/litre "
              f"(DEMO price)")
        print(f"   {result.availability_label} | {result.queue_label} "
              f"({queue_text})")
        print(f"   Verdict: {result.verdict}")


def _results_json(results: list[StationResult]) -> list[dict]:
    return [
        {
            "station": r.station,
            "area": r.area,
            "fuel_type": r.fuel_type,
            "fuel_label": r.fuel_label,
            "price_per_litre_ngn": r.price_per_litre,
            "availability": r.availability,
            "availability_label": r.availability_label,
            "queue": r.queue,
            "queue_label": r.queue_label,
            "queue_minutes": r.queue_minutes,
            "verdict": r.verdict,
            "demo": True,
        }
        for r in results
    ]


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _interactive() -> tuple[str | None, str | None]:
    print("Find fuel near you (DEMO data only).\n")
    print("Areas covered: " + ", ".join(list_areas()))
    print("Fuel types: " + ", ".join(
        f"{code} ({label})" for code, label in FUEL_TYPES.items()))
    print("Leave a field blank for 'any'.\n")
    area = _ask("Area: ") or None
    fuel = _ask("Fuel type (PMS / AGO / DPK, or petrol / diesel / "
                "kerosene): ") or None
    return area, fuel


def _example() -> tuple[str | None, str | None]:
    """The built-in DEMO example: PMS in Keffi."""
    return "Keffi", "PMS"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Find fuel by station (DEMO data): availability, "
                    "price per litre and queue length, ranked best-first."
    )
    parser.add_argument("--area", help="Area to search, e.g. Keffi")
    parser.add_argument("--fuel",
                        help="Fuel type: PMS, AGO or DPK "
                             "(or petrol, diesel, kerosene)")
    parser.add_argument("--example", action="store_true",
                        help="Show the built-in DEMO example: PMS in Keffi")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the area and fuel type interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the results as JSON")
    args = parser.parse_args(argv)

    if args.example:
        area, fuel = _example()
    elif args.interactive or len(sys.argv) == 1:
        area, fuel = _interactive()
    else:
        area, fuel = args.area, args.fuel

    if fuel is not None and fuel.strip() and normalise_fuel_type(fuel) is None:
        print(f"Unknown fuel type: '{fuel}'. Use PMS, AGO or DPK "
              "(or petrol, diesel, kerosene).")
        return 2

    results = find_stations(area=area, fuel_type=fuel)

    if args.json:
        print(json.dumps(_results_json(results), indent=2))
    else:
        _print_results(results, area, fuel)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
