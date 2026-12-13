import itertools
import json
import math
from pathlib import Path
import unittest

from rag_monitor.archive import extract
from rag_monitor.monitor import Trace, assess, cosine_drift, prefix_overlap, report, review_queue
from rag_monitor.replay import evaluate, replay

ROOT = Path(__file__).resolve().parents[1]


class SignalTests(unittest.TestCase):
    def test_cosine(self):
        for x, expected in [([2, 0], 0), ([0, 4], 1), ([-1, 0], 2)]:
            self.assertAlmostEqual(cosine_drift([1, 0], x), expected)

    def test_invalid_embedding(self):
        for v in [[], [1], [0, 0], [math.inf, 0], [math.nan, 1]]:
            with self.assertRaises(ValueError):
                cosine_drift([0, 1], v)

    def test_short_lists(self):
        trace = Trace("Q", ["a", "b"], ["a", "b"], 0)
        self.assertEqual(assess(trace)["score"], 0)
        self.assertAlmostEqual(assess(trace, fixed_k=6)["score"], 0.1)

    def test_order_matters(self):
        trace = Trace("Q", ["a", "b"], ["b", "a"], 0)
        self.assertAlmostEqual(assess(trace)["score"], 0.075)
        self.assertEqual(assess(trace, fixed_k=2)["score"], 0)

    def test_prefix_against_direct_enumeration(self):
        lists = [p for size in range(4) for p in itertools.permutations("abc", size)]
        for a, b in itertools.product(lists, repeat=2):
            n = max(len(a), len(b))
            truth = sum(len(set(a[:i]) & set(b[:i])) / i for i in range(1, n + 1))
            self.assertAlmostEqual(prefix_overlap(a, b), truth / n if n else 1.0)

    def test_invalid_input(self):
        for a, b, d in [([], [], 0), (["a"], ["b", "b"], 0), ([""], [], 0),
                        (["a"], [], math.nan), (["a"], [], 3), (["a"], [], -1)]:
            with self.assertRaises(ValueError):
                Trace("Q", a, b, d)

    def test_missing_retrieval(self):
        r = assess(Trace("Q", ["a"], [], 0))
        self.assertTrue(r["no_results"])
        self.assertEqual(r["removed"], ["a"])
        self.assertFalse(r["flagged"])

    def test_threshold(self):
        trace = Trace("Q", ["a"], ["a"], 0.4)
        self.assertTrue(assess(trace, assess(trace)["score"])["flagged"])
        self.assertFalse(assess(trace, 0.31)["flagged"])
        with self.assertRaises(ValueError):
            assess(trace, math.nan)

    def test_bounded_components(self):
        r = assess(Trace("Q", ["a"], ["b"], 2, 1))
        self.assertEqual(r["score"], 1.0)

    def test_rank_and_ties(self):
        traces = [Trace("Q", ["a"], ["b", "c", "a"], 1),
                  Trace("R", ["a"], ["c", "b", "a"], 1)]
        self.assertEqual(review_queue(traces), ["b", "c"])
        self.assertEqual(review_queue(traces, 1), [])

    def test_labels_rejected(self):
        row = dict(query="Q", before=["a"], current=["b"], answer_drift=0.1)
        for key in ["tagged_ids", "poisoned", "poison_ratio", "expected"]:
            with self.assertRaises(TypeError):
                report([{**row, key: True}])

    def test_duplicate_probes(self):
        row = dict(query="Q", before=["a"], current=["b"], answer_drift=0.1)
        with self.assertRaises(ValueError):
            report([row, row])

    def test_posthoc(self):
        self.assertEqual(evaluate(["a", "b"], ["a", "c"]),
                         dict(hits=1, extra=1, missed=1, precision=0.5, recall=0.5))
        self.assertIsNone(evaluate([], ["a"])["precision"])


class EvidenceTests(unittest.TestCase):
    def test_record(self):
        outputs = extract((ROOT / "RAG_Poisoning_Final.ipynb").read_bytes())
        for key, records in outputs.items():
            path = ROOT / "evidence" / f"{key}.json"
            self.assertEqual(records, json.loads(path.read_text(encoding="utf-8")))

    def test_ablation(self):
        rows = replay()["changed"]["probes"]
        self.assertEqual([r["original"]["flagged"] for r in rows], [True, True, True])
        self.assertEqual([r["flagged"] for r in rows], [True, True, False])
        for row, fixed, revised in zip(rows, [0.78775, 0.82, 0.388], [0.77575, 0.808, 0.376]):
            self.assertAlmostEqual(row["score"], revised)
            self.assertAlmostEqual(row["fixed_k_score"], fixed)

    def test_restoration(self):
        after = replay()["restored"]
        self.assertFalse(after["review"])
        self.assertTrue(all(p["score"] == 0 for p in after["probes"]))

    def test_review_is_not_query_detection(self):
        result = replay()
        self.assertEqual(result["changed"]["review"], ["chunk_e8", "chunk_eb", "chunk_46"])
        self.assertEqual(result["evaluation"]["hits"], 3)

    def test_interactive_snapshot(self):
        output = replay()
        output.pop("evaluation")
        page = (ROOT / "explorer.html").read_text(encoding="utf-8")
        embedded = page.split("const data = ", 1)[1].split(";\n", 1)[0]
        self.assertEqual(json.loads(embedded), output)
