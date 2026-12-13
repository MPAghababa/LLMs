// Optional parity test. Run from graph_rag with Node.js 18+ and Python 3.10+.
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {execFileSync} = require("node:child_process");
const {rank} = require("../design/routes.js");
const html = readFileSync("threadline.html", "utf8");
assert(html.includes(readFileSync("design/routes.js", "utf8")));
const data = JSON.parse(html.split("<script>const graph=")[1].split(";</script>")[0]);
const expected = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", `
import json
from threadline.graph import build
from threadline.retrieve import Request, search
graph, _ = build()
queries = [(e, edge["kind"], edge["color"]) for e, links in graph["events"].items() for edge in links]
queries.extend((e, k, "") for e, k in sorted(set((e,k) for e,k,_ in queries)))
print(json.dumps([[e,k,c,search(graph, Request(e,k,c))] for e,k,c in queries]))
`], {maxBuffer: 16 * 1024 * 1024, encoding: "utf8"}));
for (const [event, kind, color, hits] of expected) {
  const actual = rank(data, {event, kind, color, ceiling:null}).slice(0,5);
  assert.deepEqual(actual, hits, [event,kind,color].join(" / "));
}
console.log(expected.filter(x => x[2]).length + " queries with colour");
console.log(expected.length + " total queries agree across Python and JavaScript.");
