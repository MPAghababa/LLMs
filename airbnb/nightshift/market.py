"""Aggregate a listing snapshot without exporting individual listing details."""
import csv
from collections import defaultdict
from hashlib import sha256
from math import exp, isfinite
from pathlib import Path
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "airbnb_reduced.csv"


def summarize(source=SOURCE):
    groups = defaultdict(list)
    seen = set()
    with source.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            code = record["id"]
            key = record["city"], record["room_type"]
            if not code or code in seen or not all(key):
                raise ValueError("Expected a unique listing ID, city and room type.")
            seen.add(code)
            price = exp(float(record["log_price"]))
            if not isfinite(price) or price < .01:
                raise ValueError("Invalid listing price.")
            groups[key].append(round(price * 100))
    if not groups:
        raise ValueError("Empty listing sample.")
    markets = []
    for (city, room), prices in sorted(groups.items()):
        if len(prices) < 2:
            raise ValueError("Need at least two prices in each group.")
        lower, _, upper = quantiles(prices, n=4, method="inclusive")
        markets.append(dict(city=city, room=room, count=len(prices),
                            q1=round(lower), rate=round(median(prices)), q3=round(upper)))
    return dict(rows=len(seen), markets=markets, sha256=sha256(source.read_bytes()).hexdigest())
