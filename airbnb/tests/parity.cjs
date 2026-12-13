// From airbnb, run node tests/parity.cjs with Python 3.10+ and Node 18+.
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const fs = require("node:fs");
const {solve,hurdle} = require("../web/app.js");
const html = fs.readFileSync("night-shift.html","utf8");
assert(html.includes(fs.readFileSync("web/app.js","utf8")));
const data = JSON.parse(html.split("const snapshot=")[1].split(";</script>")[0]);
assert.deepEqual(data,require("../markets.json"));
const reference = JSON.parse(execFileSync(process.env.PYTHON || "python3",["-c",`
import json
from nightshift.policy import solve, hurdle, GRID
from pathlib import Path
markets = json.loads(Path("markets.json").read_text())["markets"]
results = []
for market in markets:
    rate = market["rate"]
    for n in range(1,30):
        hurdles = [hurdle(rate,n,pct)["required"] for pct in GRID]
        policies = []
        for step in range(4,17):
            plan = solve(rate,n,step/2)
            policies.append([plan["chosen"],min(plan["losses"])])
        results.append([rate,n,hurdles,policies])
print(json.dumps(results))
`],{encoding:"utf8",maxBuffer:8*1024*1024}));
let checks = 0, policies = 0;
for (const [rate,n,hurdles,plans] of reference) {
  hurdles.forEach((v,i)=>{
    assert.equal(hurdle(rate,n,i+70).required,v);
    checks++;
  });
  plans.forEach(([chosen,loss],i)=>{
    const actual=solve(rate,n,2+i/2);
    assert.equal(actual.chosen,chosen);
    assert(Math.abs(actual.losses[chosen]-loss)<1e-6);
    policies++;
  });
}
console.log(checks+" whole-night thresholds and "+policies+" minimax decisions agree.");
