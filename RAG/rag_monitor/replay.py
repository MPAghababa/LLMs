"""Compare monitor versions on the archived traces and score the review queue."""
import json
from pathlib import Path
from .monitor import Trace, assess, report

ROOT = Path(__file__).resolve().parents[1]


def compare(rows, *, k=6, threshold=0.65):
    result = report(rows, threshold)
    for row, probe in zip(rows, result["probes"], strict=True):
        probe["fixed_k_score"] = assess(Trace(**row), threshold, fixed_k=k)["score"]
        probe["before"] = row["before"]
        probe["current"] = row["current"]
    return result


def evaluate(queue, tagged):
    """Post-hoc comparison. Missing denominators have no defined rate."""
    selected, positives = set(queue), set(tagged)
    hits = len(selected & positives)
    return {"hits": hits, "extra": len(selected - positives),
            "missed": len(positives - selected),
            "precision": hits / len(selected) if selected else None,
            "recall": hits / len(positives) if positives else None}


def replay(path=ROOT / "evidence"):
    # Finish scoring both saved traces before opening the reference file.
    output = {name: compare(json.loads((path / f"{name}.json").read_text(encoding="utf-8")))
              for name in ("changed", "restored")}
    ref = json.loads((path / "reference.json").read_text(encoding="utf-8"))
    if (ref["k"], ref["cutoff"]) != (6, 0.65):
        raise ValueError("The case study assumes k=6 and a 0.65 cutoff.")
    for name, result in output.items():
        for probe, original in zip(result["probes"], ref["original"][name], strict=True):
            if probe["query"] != original["query"]:
                raise ValueError("Query order changed.")
            probe["original"] = original
    output["evaluation"] = evaluate(output["changed"]["review"], ref["tagged_ids"])
    return output


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, allow_nan=False))
