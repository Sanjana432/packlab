from itertools import product
from random import Random
import unittest

from packlab.engine import DEMOS, compare


def exhaustive_count(sizes, capacity):
    """Enumerate carton assignments for tiny test inputs."""
    for count in range(1, len(sizes)):
        for assignment in product(range(count), repeat=len(sizes)):
            weights, volumes = [0] * count, [0] * count
            for carton, (weight, volume) in zip(assignment, sizes):
                weights[carton] += weight
                volumes[carton] += volume
            if max(weights) <= capacity and max(volumes) <= capacity:
                return count
    return len(sizes)


class PackingTests(unittest.TestCase):
    def test_workshop_uses_two_cartons_with_largest_first(self):
        report = compare(DEMOS["kits"])
        self.assertEqual(len(report["baseline"]), 3)
        self.assertEqual(len(report["largest_first"]), 2)
        self.assertEqual(len(report["best"]), 2)
        self.assertTrue(report["proven"])

    def test_small_search_agrees_with_exhaustive_results(self):
        rng = Random(17)
        for _ in range(30):
            sizes = [(rng.randrange(1, 8), rng.randrange(1, 8)) for _ in range(5)]
            raw = "item,grams,ml\n" + "\n".join(f"item{i},{g},{v}" for i, (g, v) in enumerate(sizes))
            report = compare(raw, 10, 10)
            self.assertTrue(report["proven"])
            self.assertEqual(len(report["best"]), exhaustive_count(sizes, 10))
            for method in ("baseline", "largest_first", "best"):
                boxes = report[method]
                self.assertCountEqual([item for box in boxes for item in box["items"]], [f"item{i}" for i in range(5)])
                self.assertTrue(all(box["grams"] <= 10 and box["ml"] <= 10 for box in boxes))

    def test_large_unproven_result_is_labeled(self):
        raw = "item,grams,ml\n" + "\n".join(f"item{i},6,6" for i in range(13))
        report = compare(raw, 10, 10)
        self.assertEqual(len(report["best"]), 13)
        self.assertLess(report["lower_bound"], 13)
        self.assertFalse(report["proven"])

    def test_rejects_duplicate_and_oversized_items(self):
        for bad in ("a,2,2\na,1,1", "a,11,1", "a,1,11", "a,0,1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare("item,grams,ml\n" + bad, 10, 10)
