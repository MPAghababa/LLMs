// Run from real_estate with Python 3.10+ and Node 18+.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {execFileSync} = require("node:child_process");
const {search} = require("../web/engine.js");
const html = fs.readFileSync("the-500-gap.html","utf8");
assert(html.includes(fs.readFileSync("web/engine.js","utf8")));
const data = JSON.parse(html.split("const data=")[1].split(";</script>")[0]);
const reference = JSON.parse(execFileSync(process.env.PYTHON||"python3",["-c",`
from ames.search import Brief, search
from ames.source import records
from dataclasses import asdict
from itertools import product
import json
_,sales=records()
cases=[]
for args in product([125000,200000,200499,200500,325000],[1500,1826,2000,2500,4000],
                    [0,2,3,4,5,8],["Fa","TA","Gd","Ex"],[False,True]):
    q=Brief(*args)
    result=search(sales,q)
    cases.append([asdict(q),result.eligible,[s.id for s in result.matches],
                  [asdict(e) for e in result.alternatives]])
print(json.dumps(cases))
`],{encoding:"utf8",maxBuffer:16*1024*1024}));
for (const [q,count,ids,edits] of reference) {
  const {pool,matches,alternatives}=search(data.sales,q);
  assert.equal(pool.length,count);
  assert.deepEqual(matches.map(s=>s.id),ids);
  assert.deepEqual(alternatives,edits);
}
console.log(reference.length+" searches agree across both engines.");
