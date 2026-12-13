"""Run from the project directory with python -m unittest discover -s tests."""
import json
from pathlib import Path
import unittest

import numpy as np

from steering.directions import fit
from steering.evidence import DEFAULT, extract
from steering.intervention import steer

ROOT = Path(__file__).resolve().parents[1]
RUN = json.loads((ROOT / "results/run.json").read_text(encoding="utf-8"))


class DirectionTests(unittest.TestCase):
    def setUp(self):
        # Within-class variance is 1. Class offsets are zero at L0 and ±2 at L1.
        self.states = np.array([[[[1], [1]], [[-1], [3]]],
                                [[[1], [-1]], [[-1], [-3]]]], dtype=float)

    def test_separation(self):
        result = fit(self.states)
        self.assertEqual(result.layer, 1)
        np.testing.assert_allclose(result.scores, [0, 4 / (1 + 1e-8)])

    def test_unit_and_zero_directions(self):
        result = fit(self.states)
        np.testing.assert_allclose(result.vectors[:, :, 0], [[0, 1], [0, -1]])

    def test_audience_order_and_translation(self):
        left = fit(self.states)
        right = fit(self.states[::-1] + 12)
        np.testing.assert_allclose(left.vectors[::-1], right.vectors)
        np.testing.assert_allclose(left.scores, right.scores)

    def test_bad_states(self):
        for bad in [[], np.zeros((2, 1, 3, 8)), np.zeros((2, 2, 1, 0)),
                    np.full((2, 2, 1, 2), np.nan)]:
            with self.assertRaises(ValueError):
                fit(bad)


class ArtifactTests(unittest.TestCase):
    def test_snapshot(self):
        self.assertEqual(extract(DEFAULT.read_bytes()), RUN)

    def test_summary(self):
        self.assertEqual(len(RUN["prompts"]), 5)
        self.assertEqual(len(RUN["examples"]), 4)
        metrics = RUN["summary"]
        diff = metrics["base"]["words_per_sentence"] - metrics["retail"]["words_per_sentence"]
        self.assertAlmostEqual(diff, 4.1964)
        self.assertEqual(RUN["top_layers"][0]["layer"], 27)

    def test_pairs(self):
        examples = RUN["examples"]
        identical = [row["prompt"] for row in examples if row["texts"]["base"] == row["texts"]["cfo"]]
        self.assertEqual(identical, ["Explain floating-rate debt.", "Explain valuation multiple compression."])

    def test_explorer_data(self):
        app = (ROOT / "explorer.html").read_text(encoding="utf-8")
        embedded = app.split("const run = ", 1)[1].split(";\n", 1)[0]
        self.assertEqual(json.loads(embedded), RUN)


class ArrayTensor(np.ndarray):
    """Small tensor test double for hook contracts in CPU-only checks."""
    device = "cpu"

    def isfinite(self):
        return np.isfinite(self)

    def numel(self):
        return self.size

    def detach(self):
        return self

    def clone(self):
        return self.copy()

    def to(self, *, device, dtype):
        return self.astype(dtype)


class Block:
    hook = None

    def register_forward_hook(self, callback):
        self.hook = callback
        return self

    def remove(self):
        self.hook = None


class HookTests(unittest.TestCase):
    def setUp(self):
        self.block = Block()
        self.vec = np.array([1, 0]).view(ArrayTensor)
        self.hidden = np.zeros((1, 2, 2), dtype=np.float32).view(ArrayTensor)

    def test_no_effect(self):
        with steer(self.block, self.vec, 0):
            self.assertIsNone(self.block.hook)

    def test_tensor_and_cache(self):
        marker = object()
        with steer(self.block, self.vec, 3):
            result, cache = self.block.hook(None, (), (self.hidden, marker))
            self.assertIs(cache, marker)
            np.testing.assert_array_equal(result, [[[3, 0], [3, 0]]])
            np.testing.assert_array_equal(self.block.hook(None, (), self.hidden), result)
            self.assertEqual(result.dtype, self.hidden.dtype)
        self.assertIsNone(self.block.hook)

    def test_cleanup_after_error(self):
        with self.assertRaises(ValueError):
            with steer(self.block, self.vec, 3):
                self.block.hook(None, (), self.hidden[:, :, :1])
        self.assertIsNone(self.block.hook)

    def test_reject_nonfinite(self):
        with self.assertRaises(ValueError):
            with steer(self.block, self.vec, np.inf):
                self.fail("Invalid strength entered the context")
