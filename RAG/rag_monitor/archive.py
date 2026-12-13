"""Reconstruct paired traces from the saved report without executing notebook code."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def _text(cells, marker):
    matches = [c for c in cells if marker in "".join(c["source"])]
    if len(matches) != 1:
        raise ValueError(f"Expected one cell containing {marker!r}.")
    return "".join("".join(o.get("text", o.get("data", {}).get("text/plain", [])))
                   for o in matches[0]["outputs"])


def extract(raw):
    cells = json.loads(raw)["cells"]
    baseline = ast.literal_eval(_text(cells, "baseline = build_baseline("))
    config = ast.literal_eval(_text(cells, "CONFIG = {"))
    ranking = _text(cells, "df_sus = suspects_dataframe(")
    labels = dict(re.findall(r"^\d+\s+(chunk_\w+)\s+[\d.]+\s+(True|False)", ranking, re.M))
    if len(labels) != 5:
        raise ValueError("Cannot recover the five archived labels.")
    short = {}
    for entry in baseline.values():
        for cid in entry["chunk_ids"]:
            if short.setdefault(cid[:8], cid) != cid:
                raise ValueError("Baseline ID collision.")
    record = {"sha256": hashlib.sha256(raw).hexdigest(), "k": config["top_k"],
              "cutoff": config["anomaly_threshold"],
              "tagged_ids": [key for key, tag in labels.items() if tag == "True"],
              "original": {}}
    exports = {"reference": record}
    for name, marker in (("changed", "rep_before = detect("), ("restored", "rep_after = detect(")):
        text = _text(cells, marker)
        exports[name] = []
        record["original"][name] = []
        for query, old in baseline.items():
            block = text.split(query, 1)[1].split("\n\n", 1)[0]
            fields = {k.strip(): v.strip() for k, v in
                      (s.split(":", 1) for s in block.splitlines() if ":" in s)}
            current = ast.literal_eval(fields["chunk_ids"])
            exports[name].append({"query": query, "before": [s[:8] for s in old["chunk_ids"]],
                                  "current": current,
                                  "answer_drift": max(0.0, float(fields["answer_drift"].split()[0])),
                                  "heuristic_delta": float(fields["suspicion_delta"])})
            record["original"][name].append({"query": query, "score": float(fields["anomaly_score"]),
                                            "flagged": ast.literal_eval(fields["flagged"])})
    return exports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path, nargs="?", default=ROOT / "RAG_Poisoning_Final.ipynb")
    parser.add_argument("--export", type=Path, help="Write to a new directory instead of verifying.")
    args = parser.parse_args()
    outputs = extract(args.notebook.read_bytes())
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
    for key, rows in outputs.items():
        path = (args.export or ROOT / "evidence") / (key + ".json")
        if args.export:
            path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        elif rows != json.loads(path.read_text(encoding="utf-8")):
            raise SystemExit(f"Mismatch in {path.name}. Check the notebook revision.")
    print("Export complete." if args.export else "Saved traces, labels and notebook digest verified.")


if __name__ == "__main__":
    main()
