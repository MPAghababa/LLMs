"""Full-catalog ranking with seen-item exclusion and macro-averaged metrics."""
from math import log2
import numpy as np


def rank(scores, seen, k):
    values = np.asarray(scores, dtype=float).copy()
    if values.ndim != 1 or not np.isfinite(values).all() or k < 1:
        raise ValueError("Use finite, one-dimensional scores and a positive cutoff.")
    values[list(seen)] = -np.inf
    idx = np.argsort(-values, kind="stable")
    return idx[np.isfinite(values[idx])][:k]


def metrics(order, truth, k=10):
    if not truth or k <= 0:
        raise ValueError("Positive cutoff and nonempty targets required.")
    hits = [i for i, item in enumerate(order[:k]) if item in truth]
    dcg = sum(1 / log2(i + 2) for i in hits)
    ideal = sum(1 / log2(i + 2) for i in range(min(len(truth), k)))
    return np.array([bool(hits), len(hits) / len(truth), dcg / ideal])


def rerank(text, learned, seen, k=10, pool=25):
    """Restrict the learned ranker to the best unseen lexical candidates."""
    if pool < k:
        raise ValueError("The pool must cover the requested ranking.")
    short = rank(text, seen, pool)
    return short[np.argsort(-np.asarray(learned)[short], kind="stable")][:k]


def evaluate(net, basis, catalog, targets, k=10):
    users = sorted(targets)
    q = catalog.profiles[[catalog.user_index[u] for u in users]]
    text = (q @ catalog.items.T).toarray()
    learned = net.scores(basis.transform(q), basis.transform(catalog.items))
    score_sets = {"Popularity": np.broadcast_to(catalog.popularity, text.shape),
                  "Text": text, "Two towers": learned, "Blend": 0.5 * (text + learned)}
    results = {}
    for name, scores in score_sets.items():
        per_user = np.stack([metrics(rank(row, catalog.seen[u], k), targets[u], k)
                             for row, u in zip(scores, users)])
        hit, recall, ndcg = per_user.mean(axis=0)
        results[name] = dict(hits=int(per_user[:, 0].sum()), hit_rate=float(hit),
                             recall=float(recall), ndcg=float(ndcg))
    reranked = np.stack([metrics(rerank(text[i], learned[i], catalog.seen[u], k),
                                  targets[u], k) for i, u in enumerate(users)])
    hit, recall, ndcg = reranked.mean(axis=0)
    results["Rerank 25"] = dict(hits=int(reranked[:, 0].sum()), hit_rate=float(hit),
                                recall=float(recall), ndcg=float(ndcg))
    return results
