from pathlib import Path
import json
import math
import unittest

import numpy as np
from scipy.sparse import csr_matrix
from shortlist.data import Edge, ROOT, snapshot, split, targets
from shortlist.model import Towers, train, encode
from shortlist.evaluate import rank, metrics, rerank
from shortlist.run import path_hash


class CohortTests(unittest.TestCase):
    def setUp(self):
        self.rows = [Edge("a", "x", "2010-12-01", 5, "good"),
                     Edge("a", "y", "2011-06-01", 1, "poor"),
                     Edge("b", "z", "2011-07-01", 4, "good"),
                     Edge("a", "z", "2012-01-01", 5, "future")]
        self.past, self.next = split(self.rows)
        self.cat = snapshot(self.past, csr_matrix(np.eye(3)))

    def test_cutoff(self):
        self.assertEqual(self.next, self.rows[-1:])
        np.testing.assert_array_equal(self.cat.items.toarray(), np.eye(3))

    def test_seen_exclusion(self):
        self.assertEqual(self.cat.seen["a"], {0, 1})
        np.testing.assert_array_equal(self.cat.profiles.toarray()[0], [1, 0, 0])
        np.testing.assert_array_equal(rank([9, 10, 1], self.cat.seen["a"], 10), [2])

    def test_eligibility(self):
        future = self.next + [Edge("a", "x", "2012-05-01", 5, ""),
                              Edge("new", "z", "2012-05-01", 5, ""),
                              Edge("b", "x", "2012-07-01", 3, ""),
                              Edge("b", "new", "2012-07-01", 5, "")]
        self.assertEqual(targets(self.cat, future), {"a": {2}})

    def test_shuffled_feature_count(self):
        with self.assertRaises(ValueError):
            snapshot(self.rows, csr_matrix(np.eye(3)))


class EncoderTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(8)
        self.q = rng.normal(size=(5, 3))
        self.v = rng.normal(size=(5, 4, 3))
        self.net = Towers(rng.normal(size=(3, 2)), rng.normal(size=(3, 2)))

    def test_both_gradients(self):
        loss, analytic = self.net.gradients(self.q, self.v)
        self.assertTrue(np.isfinite(loss))
        delta = 1e-6
        for matrix, expected in zip((self.net.user, self.net.item), analytic):
            for idx in np.ndindex(matrix.shape):
                initial = matrix[idx]
                matrix[idx] = initial + delta
                high, _ = self.net.gradients(self.q, self.v)
                matrix[idx] = initial - delta
                low, _ = self.net.gradients(self.q, self.v)
                matrix[idx] = initial
                self.assertAlmostEqual(expected[idx], (high-low)/(2*delta), places=5)

    def test_business_encoder_changes_ranking(self):
        net = Towers(np.eye(2), np.eye(2))
        before = net.scores(np.eye(2), np.eye(2))
        net.item = net.item[:, ::-1]
        after = net.scores(np.eye(2), np.eye(2))
        self.assertFalse(np.array_equal(before.argmax(1), after.argmax(1)))

    def test_permutation(self):
        x = self.v[0]
        np.testing.assert_allclose(self.net.scores(self.q, x[::-1]),
                                   self.net.scores(self.q, x)[:, ::-1])

    def test_normalization(self):
        x = encode(np.vstack([np.zeros(3), self.q]), self.net.user)
        np.testing.assert_allclose(np.linalg.norm(x, axis=1), [0] + [1] * 5)

    def test_learning(self):
        a, _ = train(self.q, self.v, epochs=0)
        b, losses = train(self.q, self.v, epochs=5)
        self.assertLess(losses[-1], losses[0])
        for old, new in [(a.user, b.user), (a.item, b.item)]:
            self.assertFalse(np.allclose(old, new))


class RankingTests(unittest.TestCase):
    def test_ties(self):
        np.testing.assert_array_equal(rank([1, 1, 1], set(), 2), [0, 1])

    def test_rerank(self):
        text, dense = [4, 3, 2, 1], [0, 1, 7, 9]
        np.testing.assert_array_equal(rerank(text, dense, set(), 2, 2), [1, 0])
        np.testing.assert_array_equal(rerank(text, dense, {0}, 2, 2), [2, 1])

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            rank([1, np.nan], set(), 1)

    def test_discount(self):
        hit, recall, ndcg = metrics([0, 1, 4], {1, 4}, 2)
        self.assertEqual(hit, 1)
        self.assertEqual(recall, 0.5)
        self.assertAlmostEqual(ndcg, 1/(math.log2(3)+1))

    def test_source_digest(self):
        info = json.loads((ROOT/'assets/benchmark.json').read_text(encoding="utf-8"))
        self.assertEqual(path_hash(ROOT/'yelp.csv'), info["sha256"])

    def test_html_matches_results(self):
        html = (ROOT/'taste-test.html').read_text(encoding="utf-8")
        model = json.loads(html.split('const catalog=')[1].split(';</script>')[0])
        info = json.loads((ROOT/'assets/benchmark.json').read_text(encoding="utf-8"))
        self.assertEqual(info["top10"], model["results"])
        self.assertEqual(len(model["labels"]), info["history_items"])
        self.assertEqual(len(model["dense"]), info["history_items"])
        self.assertEqual(model["users"], info["eligible_users"])
        self.assertNotIn("user_id", model)
