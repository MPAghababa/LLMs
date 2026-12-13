"""Independent oracle and regression tests for Ames retrieval."""
from dataclasses import replace
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ames.build import build
from ames.search import Brief, Edit, Sale, search
from ames.source import ROOT, records, replay


class SearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.sales = records()

    def test_opening_pair(self):
        result = search(self.sales, Brief())
        self.assertEqual([s.id for s in result.matches], [1299,524])
        self.assertEqual({s.condition for s in result.matches}, {"Partial"})
        self.assertEqual(result.alternatives, ())

    def test_smallest_single_changes(self):
        q = Brief(normal=True)
        result = search(self.sales,q)
        self.assertEqual(result.alternatives, (Edit(0,174,(483,)), Edit(500,0,(1174,))))
        for field, miss, hit, target in [
                ("area",1827,1826,483), ("budget",200499,200500,1174)]:
            self.assertFalse(search(self.sales,replace(q,**{field:miss})).matches)
            self.assertEqual(search(self.sales,replace(q,**{field:hit})).matches[0].id,target)

    def test_multiple_paths_and_preserved_constraints(self):
        q=Brief(200000,2500,4,"Ex",True)
        edits=search(self.sales,q).alternatives
        self.assertEqual(len(edits),4)
        for e in edits:
            hits=search(self.sales,replace(q,budget=q.budget+e.dollars,area=q.area-e.sqft)).matches
            self.assertEqual(set(e.ids),{s.id for s in hits})
            self.assertTrue(all(s.condition=="Normal" and s.beds>=4 and s.kitchen=="Ex" for s in hits))

    def test_ties_and_dominated_changes(self):
        def row(i,p,a):
            return Sale(i,p,a,3,"Ex","Normal",2008)
        sales=[row(5,200100,1850),row(4,200100,1850),row(6,200101,1850),row(7,200100,1800)]
        self.assertEqual(search(sales,Brief()).alternatives,(Edit(100,150,(4,5)),))

    def test_exhaustive_dominance_oracle(self):
        # Compare the sweep with pairwise dominance on independent small samples.
        for start in range(0,len(self.sales),80):
            group=self.sales[start:start+80]
            for b,a in product([100000,165000,250000],[1700,2600,3800]):
                eligible=[s for s in group if s.condition=="Normal" and s.beds>=3 and s.kitchen in {"Gd","Ex"}]
                points={(max(s.price-b,0),max(a-s.area,0)) for s in eligible}
                oracle={(x,y) for x,y in points if not any(u<=x and v<=y and (u,v)!=(x,y) for u,v in points)}
                actual=search(group,Brief(b,a,3,"Gd",True))
                self.assertEqual(({(0,0)} if actual.matches else {(e.dollars,e.sqft) for e in actual.alternatives}),oracle)

    def test_empty_pool(self):
        result=search(self.sales,Brief(beds=9))
        self.assertEqual((result.eligible,result.matches,result.alternatives),(0,(),()))

    def test_bad_arguments(self):
        for args in [dict(area=-1),dict(beds=1.5),dict(kitchen="A"),dict(budget=True),dict(normal=1)]:
            with self.assertRaises(ValueError):
                Brief(**args)

    def test_replay(self):
        case=replay(ROOT,self.rows)
        self.assertEqual(case["ids"],[15,100,45])
        self.assertEqual(case["good"],41)
        self.assertEqual([s.kitchen for s in self.sales if s.id in case["ids"]],["TA"]*3)

    def test_build(self):
        with TemporaryDirectory(dir=ROOT) as folder:
            build(out=Path(folder))
            self.assertEqual((ROOT/"the-500-gap.html").read_bytes(),(Path(folder)/"the-500-gap.html").read_bytes())


if __name__ == "__main__":
    unittest.main()
