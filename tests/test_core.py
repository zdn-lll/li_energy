from __future__ import annotations

import unittest

from li_energy.core import compute_energy, mark_outliers, weighted_drive_consumption


class EnergyFormulaTests(unittest.TestCase):
    def test_formula_matches_requested_definition(self):
        result = compute_energy(3380.6, 80.0, 24578.8)
        self.assertTrue(result["valid"])
        self.assertAlmostEqual(result["net_energy_kwh"], 3300.6, places=3)
        self.assertAlmostEqual(result["kwh_per_100km"], 13.429, places=3)
        self.assertAlmostEqual(result["kwh_per_km"], 0.13429, places=5)

    def test_missing_km_is_not_silently_replaced(self):
        result = compute_energy(1000, 50, 0)
        self.assertFalse(result["valid"])
        self.assertIn("累计里程", result["error"])
        self.assertIsNone(result["kwh_per_100km"])

    def test_missing_charge_is_invalid(self):
        result = compute_energy(None, 50, 1000)
        self.assertFalse(result["valid"])
        self.assertIn("充电量", result["error"])

    def test_remaining_greater_than_charge_flags_data_error(self):
        result = compute_energy(10, 80, 1000)
        self.assertFalse(result["valid"])
        self.assertIn("小于剩余电量", result["error"])

    def test_official_drive_comparison(self):
        rows = [
            {"mileage_km": 100, "drive_kwh": 14},
            {"mileage_km": 300, "drive_kwh": 40},
        ]
        result = weighted_drive_consumption(rows)
        self.assertEqual(result["mileage_km"], 400)
        self.assertEqual(result["drive_kwh"], 54)
        self.assertEqual(result["avg_drive_kwh_100km"], 13.5)


class OutlierTests(unittest.TestCase):
    def test_marks_extreme_day_without_dropping(self):
        days = [
            {"date": f"2026-05-0{i}", "elec_kwh": 10 + i, "mileage_km": 70}
            for i in range(1, 6)
        ]
        days.insert(1, {"date": "2026-05-02", "elec_kwh": 231.1, "mileage_km": 612.4})
        marked = mark_outliers(days)
        self.assertEqual(len(marked), len(days))
        outlier = next(d for d in marked if d["date"] == "2026-05-02")
        self.assertTrue(outlier["is_outlier"])
        self.assertEqual(outlier["elec_kwh"], 231.1)
        self.assertIn("单日驱动电耗", outlier["outlier_reason"])
        other = next(d for d in marked if d["date"] == "2026-05-03")
        self.assertFalse(other["is_outlier"])

    def test_small_sample_does_not_flag(self):
        days = [{"date": "2026-01-01", "elec_kwh": 200, "mileage_km": 1000}]
        marked = mark_outliers(days)
        self.assertFalse(marked[0]["is_outlier"])


if __name__ == "__main__":
    unittest.main()
