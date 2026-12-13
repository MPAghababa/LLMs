import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nightshift.build import build
from nightshift.market import ROOT, summarize
from nightshift.policy import GRID, expected_nights, hurdle, quote, solve


class PricingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "markets.json").read_text(encoding="utf-8"))

    def test_snapshot(self):
        self.assertEqual(self.data, summarize())
        self.assertEqual(sum(x["count"] for x in self.data["markets"]), 14822)
        self.assertEqual(len(self.data["markets"]), 18)
        self.assertEqual(len({x["city"] for x in self.data["markets"]}), 6)

    def test_integer_break_even(self):
        self.assertEqual(hurdle(16000,20,125),
            dict(price=20000,baseline=320000,required=16,feasible=True,difference=4))
        self.assertEqual(quote(6650, 125), 8313)

    def test_capacity(self):
        self.assertFalse(hurdle(16000,29,70)["feasible"])
        self.assertEqual(hurdle(16000,21,70)["required"],30)
        self.assertTrue(hurdle(16000,21,70)["feasible"])

    def test_minimal_whole_nights_all_markets(self):
        for m in self.data["markets"]:
            for nights in range(1,30):
                for pct in GRID:
                    h = hurdle(m["rate"], nights, pct)
                    q, p = h["required"], h["price"]
                    self.assertLess((q-1)*p, h["baseline"])
                    self.assertGreaterEqual(q*p, h["baseline"])

    def test_anchor_and_order(self):
        for nights in range(1,30):
            for k in (1, 2.5, 4, 8):
                values = [expected_nights(nights, p/100, k) for p in GRID]
                self.assertAlmostEqual(values[30], nights)
                self.assertTrue(0 < values[-1] < values[0] < 30)
                self.assertEqual(values, sorted(values,reverse=True))

    def test_price_independent_demand(self):
        self.assertEqual(max(GRID, key=lambda p:p*expected_nights(20,p/100,0)),150)

    def test_minimax(self):
        result = solve(16000,20,4)
        self.assertEqual(result["prices"][result["chosen"]],19520)
        self.assertAlmostEqual(min(result["losses"])/100,477.02,places=2)
        for m in self.data["markets"]:
            for n in [1,10,20,29]:
                for high in [2,4,8]:
                    result = solve(m["rate"],n,high)
                    # Independently evaluate the odds formulation.
                    curves = []
                    for k in (1,(1+high)/2,high):
                        revenue = []
                        for p in result["prices"]:
                            odds = n/(30-n)*(m["rate"]/p)**k
                            revenue.append(p*30*odds/(1+odds))
                        curves.append([max(revenue)-r for r in revenue])
                    losses = list(map(max,zip(*curves)))
                    self.assertAlmostEqual(losses[result["chosen"]],min(losses),places=6)

    def test_invalid_inputs(self):
        for args in [(0,10,100),(15000,0,100),(1000,30,100),(1000,10,151),(1,True,77)]:
            with self.assertRaises(ValueError):
                hurdle(*args)
        for high in (float("nan"),9,0):
            with self.assertRaises(ValueError):
                solve(16000,20,high)

    def test_reproducible_assets(self):
        with TemporaryDirectory(dir=ROOT) as folder:
            build(out=Path(folder))
            for name in ("night-shift.html","four-nights.svg","markets.json"):
                self.assertEqual((ROOT/name).read_bytes(), (Path(folder)/name).read_bytes(),name)


if __name__ == "__main__":
    unittest.main()
