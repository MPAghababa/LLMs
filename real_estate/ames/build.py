"""Compile the offline case study and a small notebook replay."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from .source import ROOT, records, replay
from .search import Brief, search


def build(source=ROOT, out=ROOT):
    rows, sales = records(source)
    opening = search(sales, Brief())
    strict = search(sales, Brief(normal=True))
    if [s.id for s in opening.matches] != [1299, 524] or [
        (e.dollars, e.sqft) for e in strict.alternatives
    ] != [(0,174),(500,0)]:
        raise ValueError("Opening example changed. Review the illustration and README.")
    bundle = dict(sales=[dict(asdict(s),built=int(r["YearBuilt"])) for s,r in zip(sales,rows)], replay=replay(source, rows))
    page = (ROOT/"web/page.html.in").read_text(encoding="utf-8")
    for token, filename in (("__ENGINE__", "engine.js"), ("__APP__", "app.js")):
        page = page.replace(token, (ROOT/"web"/filename).read_text(encoding="utf-8"))
    payload = json.dumps(bundle, separators=(",", ":")).replace("<", r"\u003c")
    out.mkdir(exist_ok=True, parents=True)
    (out/"the-500-gap.html").write_text(page.replace("__BUNDLE__", payload),
                                        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args()
    build(args.source, args.out)
