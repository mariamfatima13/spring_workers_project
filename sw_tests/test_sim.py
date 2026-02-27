import math
import unittest

from spring_workers.sim import run_simulation


class TestSpringWorkers(unittest.TestCase):
    def test_all_fruits_loaded(self):
        res = run_simulation(fruit_count=50, picker_count=5, crate_capacity=7, seed=42, quiet=True)
        loaded = [f.id for c in res.truck for f in c.items]
        self.assertEqual(len(loaded), 50)
        self.assertEqual(len(set(loaded)), 50)

    def test_crate_capacity_never_exceeded(self):
        res = run_simulation(fruit_count=41, picker_count=4, crate_capacity=6, seed=1, quiet=True)
        for c in res.truck:
            self.assertLessEqual(len(c.items), 6)

    def test_expected_number_of_crates(self):
        fruit_count = 23
        crate_capacity = 6
        res = run_simulation(fruit_count=fruit_count, picker_count=3, crate_capacity=crate_capacity, seed=7, quiet=True)
        expected = math.ceil(fruit_count / crate_capacity)
        self.assertEqual(len(res.truck), expected)

    def test_zero_fruits(self):
        res = run_simulation(fruit_count=0, picker_count=2, crate_capacity=5, seed=1, quiet=True)
        self.assertEqual(len(res.truck), 0)


if __name__ == "__main__":
    unittest.main()
