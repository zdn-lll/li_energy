from __future__ import annotations

import unittest

from li_energy.parsers import (
    merge_charge_stats,
    normalize_start_time,
    parse_charge_sessions,
    parse_charge_stats,
    parse_daily_csv,
    parse_travel_aggregate,
    parse_travel_monthly,
    parse_travel_months,
)


class TravelParserTests(unittest.TestCase):
    def test_months_list(self):
        payload = {"code": 0, "data": [
            {"year": 2026, "month": 11, "travelMileage": 2402.1, "elecEnergy": 327.2},
            {"year": 2026, "month": 12, "mileage": 2830.4, "driveKwh": 355.4},
        ]}
        rows = parse_travel_months(payload)
        self.assertEqual([(r["year"], r["month"]) for r in rows], [(2026, 11), (2026, 12)])
        self.assertEqual(rows[1]["mileage_km"], 2830.4)
        self.assertEqual(rows[1]["drive_kwh"], 355.4)

    def test_monthly_sums_daily_when_summary_missing(self):
        payload = {"code": 0, "data": {
            "dailyList": [
                {"dayOfMonth": 2, "mileage": 120, "elecEnergy": 18.5, "fuelConsumption": 0},
                {"dayOfMonth": 1, "mileage": 80.2, "elecEnergy": 11.1},
            ]
        }}
        row = parse_travel_monthly(payload, 2026, 12)
        self.assertEqual(row["mileage_km"], 200.2)
        self.assertEqual(row["drive_kwh"], 29.6)
        self.assertEqual(len(row["daily"]), 2)
        self.assertEqual(row["daily"][0]["date"], "2026-12-01")

    def test_monthly_uses_api_summary_over_daily_rounding(self):
        payload = {"data": {
            "travelMileage": 1000.5, "elecEnergy": 135.0,
            "dailyList": [{"dayOfMonth": 1, "mileage": 999, "elecEnergy": 100}],
        }}
        row = parse_travel_monthly(payload, 2026, 12)
        self.assertEqual(row["mileage_km"], 1000.5)
        self.assertEqual(row["drive_kwh"], 135.0)

    def test_aggregate_prefers_aggregate_and_does_not_read_daily_lists(self):
        payload = {"data": {
            "summary": {"totalMileage": 24578.8, "companionDays": 295},
            "dailyList": [{"mileage": 999999}],
        }}
        result = parse_travel_aggregate(payload)
        self.assertTrue(result["found"])
        self.assertEqual(result["total_km"], 24578.8)
        self.assertEqual(result["days"], 295)

    def test_aggregate_empty_is_explicit(self):
        result = parse_travel_aggregate({"data": {}})
        self.assertFalse(result["found"])
        self.assertIsNone(result["total_km"])

    def test_real_year_energy_list_is_flattened_with_travel_mil(self):
        payload = {"code": 0, "success": True, "data": {
            "yearEnergyList": [{
                "year": 2026,
                "monthlyEnergyList": [
                    {"month": 12, "travelMil": "1543.2"},
                    {"month": 11, "travelMil": "2083.9"},
                ],
            }],
        }}
        rows = parse_travel_months(payload)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0]["year"], rows[0]["month"]), (2026, 11))
        self.assertEqual(rows[1]["mileage_km"], 1543.2)
        self.assertEqual(rows[1]["drive_kwh"], 0.0)

    def test_real_aggregate_day_field_and_string_number(self):
        payload = {"code": 0, "data": {
            "day": 298, "travelMileage": "24746.4",
            "elecMileage": "24746.4", "hybridMileage": "0.0",
        }}
        result = parse_travel_aggregate(payload)
        self.assertTrue(result["found"])
        self.assertEqual(result["total_km"], 24746.4)
        self.assertEqual(result["days"], 298)
        self.assertEqual(result["elec_mileage_km"], 24746.4)

    def test_month_mapping_keyed_by_dt(self):
        payload = {"data": {"2026-12": {"travelMileage": 100, "elecEnergy": 13}}}
        rows = parse_travel_months(payload)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["year"], rows[0]["month"]), (2026, 12))


class ChargeParserTests(unittest.TestCase):
    def test_stats_and_merge_all_four_types(self):
        by_type = {
            1: parse_charge_stats({"data": [{"year": 2026, "month": 12, "chargingTimes": 4, "chargingCapacity": 100.1}]}, 1),
            2: parse_charge_stats({"data": [{"year": 2026, "month": 12, "chargingTimes": 6, "chargingCapacity": 200.2}]}, 2),
            3: parse_charge_stats({"data": [{"year": 2026, "month": 12, "chargingTimes": 1, "chargingCapacity": 30}]}, 3),
            4: parse_charge_stats({"data": [{"year": 2026, "month": 12, "chargingTimes": 2, "chargingCapacity": 40.4}]}, 4),
        }
        merged = merge_charge_stats(by_type)
        self.assertEqual(len(merged), 1)
        row = merged[0]
        self.assertAlmostEqual(row["kwh"], 370.7, places=2)
        self.assertEqual(row["times"], 13)
        self.assertAlmostEqual(row["hpc_kwh"], 40.4)
        self.assertEqual(row["sc_times"], 1)

    def test_stats_mapping_keyed_by_month(self):
        rows = parse_charge_stats({"data": {"2026-12": {"chargingTimes": 3, "chargingCapacity": 50}}}, 2)
        self.assertEqual(rows[0]["year"], 2026)
        self.assertEqual(rows[0]["month"], 12)
        self.assertEqual(rows[0]["times"], 3)

    def test_sessions_keep_all_types_and_normalize_timestamp(self):
        payload = {"data": [
            {"startTime": 1798761600000, "chargingType": 2, "chargingCapacity": 12.3},
            {"startTime": "2026-12-02 08:00:00", "chargingCapacity": 5.5},
        ]}
        rows = parse_charge_sessions(payload, 1)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["charging_type"], 1)
        self.assertEqual(rows[0]["kwh"], 12.3)
        self.assertTrue(normalize_start_time(1798761600000))

    def test_csv_chinese_headers(self):
        text = "日期,里程,电耗,油耗\n2026-05-02,612.4,231.1,0\n2026-05-03,88.8,13.2,\n"
        rows = parse_daily_csv(text)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["date"], "2026-05-02")
        self.assertEqual(rows[0]["elec_kwh"], 231.1)
        self.assertEqual(rows[1]["fuel_l"], 0)


if __name__ == "__main__":
    unittest.main()
