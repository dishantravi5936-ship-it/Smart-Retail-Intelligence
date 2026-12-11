from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.inventory.inventory_engine import (
    inventory_position,
    safety_stock,
    reorder_point,
    recommended_order_quantity,
    classify_inventory,
)


class InventoryEngineTests(unittest.TestCase):
    def test_inventory_position_reconciliation(self):
        self.assertEqual(inventory_position(100, 20, 30), 90)
        self.assertEqual(inventory_position(5, 0, 10), 0)

    def test_reorder_point_uses_lead_demand_and_safety(self):
        self.assertEqual(reorder_point(10.0, 14, 20), 40)

    def test_safety_stock_is_nonnegative(self):
        self.assertGreaterEqual(safety_stock(10.0, 2.0, 14), 0)

    def test_recommended_quantity_never_negative(self):
        self.assertGreaterEqual(recommended_order_quantity(10, 40, 30), 0)
        self.assertEqual(recommended_order_quantity(100, 40, 30), 0)

    def test_stockout_classification(self):
        self.assertEqual(classify_inventory(0, 0, 10, 5.0), "STOCKOUT_RISK")

    def test_low_stock_classification(self):
        self.assertEqual(classify_inventory(10, 10, 30, 5.0), "LOW_STOCK")

    def test_overstock_classification(self):
        self.assertEqual(classify_inventory(200, 200, 20, 2.0), "OVERSTOCK")

    def test_invalid_service_level_rejected(self):
        with self.assertRaises(ValueError):
            safety_stock(10.0, 2.0, 14, 1.5)

    def test_invalid_moq_rejected(self):
        with self.assertRaises(ValueError):
            recommended_order_quantity(10, 40, 30, 0, 1)

    def test_zero_demand_is_slow_moving(self):
        self.assertEqual(classify_inventory(100, 100, 0, 0.0), "SLOW_MOVING")


if __name__ == "__main__":
    unittest.main()
