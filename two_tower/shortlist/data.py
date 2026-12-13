"""Temporal samples built from user–business edges and dated review text."""
import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

CUTOFF = "2012-01-01"
ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Edge:
    user: str
    item: str
    day: str
    stars: int
    text: str


def read(file):
    with Path(file).open(encoding="utf-8-sig", newline="") as stream:
        rows = [Edge(r["user_id"], r["business_id"], date.fromisoformat(r["date"]).isoformat(),
                     int(r["stars"]), r["text"]) for r in csv.DictReader(stream)]
    if not rows or any(not r.user or not r.item or not 1 <= r.stars <= 5 for r in rows):
        raise ValueError("Expected user and business IDs and one to five stars.")
    return sorted(rows, key=lambda r: r.day)


def split(rows, cutoff=CUTOFF):
    return ([r for r in rows if r.day < cutoff], [r for r in rows if r.day >= cutoff])


@dataclass
class Catalog:
    ids: list
    item_index: dict
    users: list
    user_index: dict
    items: csr_matrix
    profiles: csr_matrix
    seen: dict
    popularity: np.ndarray


def _pool(keys, index, texts):
    rows, cols = zip(*((index[k], j) for j, k in enumerate(keys) if k in index))
    m = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(index), texts.shape[0]))
    return normalize(m @ texts)


def snapshot(rows, texts):
    """Aggregate available reviews only. Negative reviews count as seen."""
    if len(rows) != texts.shape[0]:
        raise ValueError("Expected one text vector per review.")
    ids = sorted({r.item for r in rows})
    users = sorted({r.user for r in rows if r.stars >= 4})
    if not users:
        raise ValueError("Need at least one positive review.")
    ii = {key: i for i, key in enumerate(ids)}
    ui = {key: i for i, key in enumerate(users)}
    items = _pool([r.item for r in rows], ii, texts)
    profiles = _pool([r.user if r.stars >= 4 else None for r in rows], ui, texts)
    seen = {user: set() for user in users}
    pop = np.zeros(len(ids), dtype=int)
    for r in rows:
        if r.user in seen:
            seen[r.user].add(ii[r.item])
        if r.stars >= 4:
            pop[ii[r.item]] += 1
    return Catalog(ids, ii, users, ui, items, profiles, seen, pop)


def targets(catalog, rows):
    """Group unseen positives for users and businesses represented at the cutoff."""
    result = {}
    for r in rows:
        if r.stars < 4 or r.user not in catalog.user_index:
            continue
        idx = catalog.item_index.get(r.item)
        if idx is not None and idx not in catalog.seen[r.user]:
            result.setdefault(r.user, set()).add(idx)
    return result


def vectorize(train):
    vec = TfidfVectorizer(stop_words="english", strip_accents="unicode", min_df=10,
                          max_df=0.7, token_pattern=r"(?u)\b[a-z]{3,}\b", sublinear_tf=True)
    return vec, vec.fit_transform(row.text for row in train)


def rolling_examples(train, texts, basis, seed=42, negatives=31):
    """Pair prior histories with later positives and sampled unobserved items."""
    rng = np.random.default_rng(seed)
    queries, choices, windows = [], [], []
    for year in range(2006, 2012):
        for month in (1, 7):
            start = f"{year}-{month:02}-01"
            end = f"{year}-07-01" if month == 1 else f"{year+1}-01-01"
            past = [r for r in train if r.day < start]
            if len(past) < negatives + 1:
                continue
            cat = snapshot(past, texts[:len(past)])
            relevant = targets(cat, (r for r in train if start <= r.day < end))
            if not relevant:
                continue
            q, v = basis.transform(cat.profiles), basis.transform(cat.items)
            count = 0
            for user, positives in sorted(relevant.items()):
                eligible = sorted(set(range(len(cat.ids))) - cat.seen[user] - positives)
                if len(eligible) < negatives:
                    continue
                for pos in sorted(positives):
                    sampled = rng.choice(eligible, negatives, replace=False)
                    queries.append(q[cat.user_index[user]])
                    choices.append(v[np.r_[pos, sampled]])
                    count += 1
            windows.append((start, count))
    if not queries:
        raise ValueError("No eligible training pairs.")
    return np.stack(queries), np.stack(choices), windows
