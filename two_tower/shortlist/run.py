"""Build the retrieval benchmark without network access."""
import argparse
import hashlib
import json
from pathlib import Path

from sklearn.decomposition import TruncatedSVD
from threadpoolctl import threadpool_limits

from .data import CUTOFF, ROOT, read, rolling_examples, snapshot, split, targets, vectorize
from .evaluate import evaluate
from .model import train


def experiment(path):
    rows = read(path)
    past, future = split(rows)
    vec, x = vectorize(past)
    basis = TruncatedSVD(n_components=64, n_iter=7, random_state=42).fit(x)
    queries, choices, windows = rolling_examples(past, x, basis)
    net, loss = train(queries, choices)
    catalog = snapshot(past, x)
    truth = targets(catalog, future)
    summary = dict(sha256=path_hash(path), cutoff=CUTOFF, rows=len(rows), history=len(past),
                   history_items=len(catalog.ids), profile_count=len(catalog.users),
                   vocabulary=len(vec.vocabulary_), training_pairs=len(queries), windows=windows,
                   losses=loss, future_positives=sum(r.stars >= 4 for r in future),
                   eligible_users=len(truth), eligible_positives=sum(map(len, truth.values())),
                   top10=evaluate(net, basis, catalog, truth))
    return summary, (vec, basis, net, catalog)


def path_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "yelp.csv")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        summary, _ = experiment(args.csv)
    text = json.dumps(summary, indent=2, allow_nan=False)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
