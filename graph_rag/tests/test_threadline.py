"""Regression and consistency checks against the two committed CSV snapshots."""
from collections import defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from threadline.export import cases, export
from threadline.graph import ROOT, STYLE, audit, build, mentions, rows
from threadline.retrieve import Request, search, context


class ThreadlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph, cls.stats = build()
        cls.styles = rows(ROOT / STYLE)

    def test_reconstruct_notebook_joins(self):
        events = defaultdict(set)
        segments = []
        for r in self.styles[:1000]:
            for piece in r["completion"].split("Outfit "):
                if piece.strip():
                    events[r["input"]].add(r["context"])
                    segments.append((r["input"], r["context"]))
        pairs = [(event, source) for profile, source in segments for event in events[profile]]
        self.assertEqual(len(pairs), 47629)
        self.assertEqual(sum(a != b for a, b in pairs), 42811)
        self.assertEqual(self.stats["audit"]["crossed_pairs"], 42811)
        self.assertEqual(self.stats["audit"]["sourced_pairs"], len(segments))

    def test_repeated_context_does_not_multiply_routes(self):
        example = dict(input="same", context="same", completion="Outfit 1. shoes")
        self.assertEqual(audit([example, example])["shared_pairs"], 2)

    def test_same_product_different_evidence(self):
        a, b, c = cases(self.graph, self.styles)
        self.assertEqual(a["product"]["id"], "10133463")
        self.assertEqual(a["product"], b["product"])
        self.assertEqual([m["source"][0] for m in [a, b, c]], [613, 405, 340])
        self.assertEqual(b["supports"], 1)
        self.assertEqual(c["product"]["id"], "10006017")

    def test_evidence_belongs_to_requested_occasion(self):
        count = 0
        for event, links in self.graph["events"].items():
            for edge in links:
                sources = edge["evidence"]
                self.assertEqual(len(sources), len({r for r, _ in sources}))
                for row_id, excerpt in sources:
                    row = self.styles[row_id-1]
                    self.assertTrue(row["context"].strip().endswith("I'm going to a " + event + "."))
                    self.assertIn(excerpt, row["completion"])
                    count += 1
        self.assertEqual(count, 13981)

    def test_no_cross_category_colour_transfer(self):
        self.assertEqual(list(mentions("Black dress shirt and boots")), [("shirt","black","Black dress shirt and boots")])
        self.assertEqual(list(mentions("Blue T-shirt, shoes")), [])

    def test_ranking_and_filters(self):
        request = Request("conference", "sandals", "brown", "Men", 499)
        hits = search(self.graph, request, 100)
        self.assertTrue(hits)
        for hit in hits:
            self.assertEqual(hit["product"]["department"], "Men")
            self.assertLessEqual(hit["product"]["price"], 499)
            self.assertEqual(hit["color"], "brown")
        general = search(self.graph, Request("beach", "sandals"), 100)
        order = [(-m["supports"], m["product"]["price"], m["product"]["id"]) for m in general]
        self.assertEqual(order, sorted(order))

    def test_no_fallback(self):
        request = Request("conference", "sandals", "brown", ceiling=0)
        self.assertEqual(json.loads(context(self.graph, request))["evidence"], [])

    def test_bad_requests(self):
        for req in (Request("unknown", "boots"), Request("concert", "cars"),
                    Request("conference", "boots", ceiling=-1), Request("concert", "boots", "unknown")):
            with self.assertRaises(ValueError):
                search(self.graph, req)
        with self.assertRaises(ValueError):
            search(self.graph, Request("concert", "boots"), 0)

    def test_rebuild(self):
        with TemporaryDirectory(dir=ROOT) as directory:
            export(ROOT, Path(directory))
            for name in ["routes.svg", "threadline.html", "audit.json"]:
                self.assertEqual((ROOT / name).read_bytes(), (Path(directory) / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
