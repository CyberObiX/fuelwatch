"""Tests for FuelWatch."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_STATIONS,
    FUEL_TYPES,
    Station,
    find_stations,
    get_price,
    list_areas,
    list_fuel_types,
    normalise_fuel_type,
    verdict_for,
)

HERE = Path(__file__).parent.parent


class TestAreaFilter(unittest.TestCase):
    def test_keffi_returns_only_keffi_stations(self):
        results = find_stations(area="Keffi")
        self.assertTrue(results)
        self.assertTrue(all(r.area == "Keffi" for r in results))

    def test_keffi_returns_both_keffi_stations(self):
        stations = {r.station for r in find_stations(area="Keffi")}
        self.assertEqual(stations, {
            "Unity Fuels (DEMO)", "Sunrise Energy Point (DEMO)",
        })

    def test_area_match_is_case_insensitive(self):
        self.assertEqual(
            find_stations(area="keffi"), find_stations(area="Keffi"))
        self.assertEqual(
            find_stations(area="ABUJA"), find_stations(area="Abuja"))

    def test_each_area_returns_its_own_stations(self):
        for area in ("Abuja", "Lafia", "Makurdi", "Nasarawa"):
            with self.subTest(area=area):
                results = find_stations(area=area)
                self.assertTrue(results)
                self.assertTrue(all(r.area == area for r in results))

    def test_unknown_area_returns_no_match(self):
        self.assertEqual(find_stations(area="Lagos"), [])
        self.assertEqual(find_stations(area="Nowhere Town"), [])

    def test_blank_area_means_any_area(self):
        self.assertEqual(find_stations(area=""),
                         find_stations(area=None))
        self.assertEqual(
            {r.area for r in find_stations(area=None)},
            set(list_areas()))


class TestFuelTypeFilter(unittest.TestCase):
    def test_pms_returns_only_pms(self):
        results = find_stations(fuel_type="PMS")
        self.assertTrue(results)
        self.assertTrue(all(r.fuel_type == "PMS" for r in results))

    def test_ago_and_dpk_filters(self):
        self.assertTrue(all(r.fuel_type == "AGO"
                            for r in find_stations(fuel_type="AGO")))
        self.assertTrue(all(r.fuel_type == "DPK"
                            for r in find_stations(fuel_type="DPK")))

    def test_fuel_aliases_are_accepted(self):
        self.assertEqual(find_stations(fuel_type="petrol"),
                         find_stations(fuel_type="PMS"))
        self.assertEqual(find_stations(fuel_type="DIESEL"),
                         find_stations(fuel_type="AGO"))
        self.assertEqual(find_stations(fuel_type="kerosene"),
                         find_stations(fuel_type="DPK"))

    def test_unknown_fuel_type_returns_no_match(self):
        self.assertEqual(find_stations(fuel_type="CNG"), [])
        self.assertEqual(find_stations(fuel_type="aviation fuel"), [])

    def test_normalise_fuel_type(self):
        self.assertEqual(normalise_fuel_type("PMS"), "PMS")
        self.assertEqual(normalise_fuel_type(" petrol "), "PMS")
        self.assertIsNone(normalise_fuel_type(""))
        self.assertIsNone(normalise_fuel_type(None))
        self.assertIsNone(normalise_fuel_type("rocket fuel"))

    def test_combined_area_and_fuel_filter(self):
        results = find_stations(area="Keffi", fuel_type="PMS")
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r.area == "Keffi" and r.fuel_type == "PMS"
                            for r in results))

    def test_no_filters_returns_every_station_fuel_pair(self):
        expected = sum(len(s.fuels) for s in DEMO_STATIONS)
        self.assertEqual(len(find_stations()), expected)

    def test_station_without_the_fuel_is_excluded(self):
        # Sunrise Energy Point (DEMO) in Keffi stocks no AGO.
        stations = {r.station
                    for r in find_stations(area="Keffi", fuel_type="AGO")}
        self.assertEqual(stations, {"Unity Fuels (DEMO)"})


class TestRanking(unittest.TestCase):
    def test_available_before_out_of_stock(self):
        results = find_stations(fuel_type="PMS")
        ranks = [r.availability for r in results]
        self.assertEqual(ranks, sorted(
            ranks, key=lambda a: {"in_stock": 0, "low": 1,
                                  "out_of_stock": 2}[a]))

    def test_out_of_stock_is_last(self):
        results = find_stations(fuel_type="PMS")
        self.assertEqual(results[-1].availability, "out_of_stock")
        self.assertEqual(results[0].availability, "in_stock")

    def test_shorter_queue_first_within_same_availability(self):
        results = [r for r in find_stations(fuel_type="PMS")
                   if r.availability == "in_stock"]
        queues = [r.queue for r in results]
        self.assertEqual(queues, sorted(
            queues, key=lambda q: {"none": 0, "short": 1, "long": 2}[q]))

    def test_cheaper_first_when_availability_and_queue_tie(self):
        # Keffi PMS: Unity (in stock, short, 965) before Sunrise (low, ...).
        results = find_stations(area="Keffi", fuel_type="PMS")
        self.assertEqual(results[0].station, "Unity Fuels (DEMO)")
        self.assertEqual(results[0].price_per_litre, 965)
        self.assertEqual(results[1].station, "Sunrise Energy Point (DEMO)")

    def test_example_search_is_ranked_best_first(self):
        results = find_stations(area="Keffi", fuel_type="PMS")
        self.assertEqual(results[0].verdict, "Short queue — worth going")
        self.assertEqual(results[-1].verdict, "Low stock — hurry, short queue")

    def test_ranking_is_total_best_first(self):
        results = find_stations()
        keys = [({"in_stock": 0, "low": 1, "out_of_stock": 2}[r.availability],
                 {"none": 0, "short": 1, "long": 2}[r.queue],
                 r.price_per_litre)
                for r in results]
        self.assertEqual(keys, sorted(keys))


class TestVerdicts(unittest.TestCase):
    def test_verdict_go_now(self):
        self.assertEqual(verdict_for("in_stock", "none"),
                         "Go now — in stock, no queue")

    def test_verdict_short_queue(self):
        self.assertEqual(verdict_for("in_stock", "short"),
                         "Short queue — worth going")

    def test_verdict_long_queue(self):
        self.assertEqual(verdict_for("in_stock", "long"),
                         "In stock but long queue — expect a wait")

    def test_verdict_low_stock(self):
        self.assertEqual(verdict_for("low", "none"),
                         "Low stock — go now before it runs out")
        self.assertEqual(verdict_for("low", "short"),
                         "Low stock — hurry, short queue")
        self.assertEqual(verdict_for("low", "long"),
                         "Low stock, long queue — only if you must")

    def test_verdict_out_of_stock(self):
        self.assertEqual(verdict_for("out_of_stock", "none"),
                         "Out of stock — skip")
        self.assertEqual(verdict_for("out_of_stock", "long"),
                         "Out of stock — skip")

    def test_every_result_carries_a_verdict(self):
        for result in find_stations():
            with self.subTest(station=result.station):
                self.assertTrue(result.verdict)
                self.assertEqual(
                    result.verdict,
                    verdict_for(result.availability, result.queue))


class TestPricesAndData(unittest.TestCase):
    def test_all_prices_are_positive_naira_amounts(self):
        for station in DEMO_STATIONS:
            for code, info in station.fuels.items():
                with self.subTest(station=station.name, fuel=code):
                    self.assertIsInstance(info.price_per_litre, int)
                    self.assertGreater(info.price_per_litre, 0)

    def test_get_price_returns_none_for_unstocked_fuel(self):
        station = next(s for s in DEMO_STATIONS
                       if s.name == "Sunrise Energy Point (DEMO)")
        self.assertIsNone(get_price(station, "AGO"))
        self.assertEqual(get_price(station, "PMS"), 940)

    def test_queue_minutes_match_queue_label(self):
        for result in find_stations():
            with self.subTest(station=result.station, fuel=result.fuel_type):
                if result.queue == "none":
                    self.assertEqual(result.queue_minutes, 0)
                else:
                    self.assertGreater(result.queue_minutes, 0)

    def test_all_demo_data_is_labelled_demo(self):
        self.assertEqual(len(DEMO_STATIONS), 10)
        for station in DEMO_STATIONS:
            self.assertIn("(DEMO)", station.name)
        for result in find_stations():
            self.assertTrue(result.demo)

    def test_no_real_brand_is_named(self):
        forbidden = ("NNPC", "Total", "Mobil", "MRS", "Shell", "Conoil",
                     "Oando", "Ardova", "Forte", "Eterna")
        blob = " ".join(s.name for s in DEMO_STATIONS)
        for brand in forbidden:
            self.assertNotIn(brand, blob)

    def test_areas_and_fuel_types_covered(self):
        self.assertEqual(list_areas(),
                         ["Keffi", "Abuja", "Lafia", "Makurdi", "Nasarawa"])
        self.assertEqual(list_fuel_types(), ["AGO", "DPK", "PMS"])
        self.assertEqual(set(FUEL_TYPES), {"PMS", "AGO", "DPK"})

    def test_no_match_case_is_empty_not_an_error(self):
        self.assertEqual(find_stations(area="Lagos", fuel_type="PMS"), [])
        self.assertEqual(find_stations(area="Keffi", fuel_type="CNG"), [])


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Unity Fuels (DEMO)", result.stdout)
        self.assertIn("Short queue — worth going", result.stdout)
        self.assertIn("DEMO DATA", result.stdout)

    def test_cli_example_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["station"], "Unity Fuels (DEMO)")
        self.assertEqual(data[0]["fuel_type"], "PMS")
        self.assertTrue(all(row["demo"] for row in data))

    def test_cli_area_and_fuel_flags(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--area", "Abuja", "--fuel", "AGO"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Capital Gate Fuels (DEMO)", result.stdout)
        self.assertIn("Green Horizon Fuels (DEMO)", result.stdout)

    def test_cli_no_match_reports_empty(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--area", "Lagos", "--fuel", "PMS"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("No stations found", result.stdout)

    def test_cli_unknown_fuel_type_is_an_error(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--fuel", "CNG"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unknown fuel type", result.stdout)


if __name__ == "__main__":
    unittest.main()
