"""Read two historical CSVs and derive typed, source-backed paths."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
STYLE = "fashion_style_instruct_train.csv"
CATALOG = "myntra_products_catalog_clean_images.csv"

# Controlled vocabulary, not an exhaustive taxonomy.
KINDS = {
    "oxfords": ("oxfords", "oxford shoes"), "sandals": ("sandals",),
    "loafers": ("loafers",), "sneakers": ("sneakers", "trainers"),
    "heels": ("heels",), "flats": ("flats",), "boots": ("boots",),
    "blazer": ("blazer",), "shirt": ("shirt", "shirts"),
    "jacket": ("jacket",), "trousers": ("trousers", "pants"),
    "chinos": ("chinos",), "jeans": ("jeans",), "dress": ("dress",),
    "skirt": ("skirt",), "shorts": ("shorts",), "sweater": ("sweater",),
    "backpack": ("backpack",), "belt": ("belt",),
    "cufflinks": ("cufflinks",), "earrings": ("earrings",), "necklace": ("necklace",),
}
COLORS = "black white brown blue navy red green beige grey pink silver gold yellow purple orange".split()
EVENT = re.compile(r"I'm going to a ([^.]+)\.$")
ALIASES = {name: key for key, names in KINDS.items() for name in names}
ITEM = re.compile(r"\b(" + "|".join(sorted(ALIASES, key=len, reverse=True)) + r")\b")
TINT = re.compile(r"\b(" + "|".join(COLORS) + r")\b")
ENDINGS = {k: k for k in KINDS}
ENDINGS["pants"] = "trousers"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def audit(styles):
    """Enumerate possible (raw event, segment) pairs before filtering or LIMIT."""
    events, fragments = defaultdict(set), Counter()
    for row in styles:
        parts = [s.strip() for s in row["completion"].split("Outfit ") if s.strip()]
        if parts:
            profile = row["input"]
            events[profile].add(row["context"])
            fragments[profile] += len(parts)
    reachable = sum(len(events[p]) * n for p, n in fragments.items())
    supported = sum(fragments.values())
    return dict(rows=len(styles), profiles=len(events), shared_pairs=reachable,
                sourced_pairs=supported, crossed_pairs=reachable-supported)


def mentions(text):
    """Yield a conservative subset of colour + category mentions and excerpts."""
    for line in text.splitlines():
        value = line.strip().lstrip("*- ").strip()
        if not value or len(value) > 220:
            continue
        for part in re.split(r"[,;:]|\band\b|\bor\b", value):
            normalized = part.lower().replace("gray", "grey")
            # In "dress shirt" the first word modifies the shirt.
            normalized = re.sub(r"\bdress\s+(?=shirts?\b|pants\b|shoes\b|trousers\b|socks\b)", "", normalized)
            for match in ITEM.finditer(normalized):
                kind = ALIASES[match[0]]
                if kind == "shirt" and re.search(r"\bt[- ]$", normalized[:match.start()]):
                    continue
                prefix = normalized[:match.start()]
                colours = list(TINT.finditer(prefix))
                if not colours:
                    continue
                color = colours[-1]
                between = prefix[color.end():]
                if len(between.split()) > 3 or ITEM.search(between):
                    continue
                yield kind, color[0], value


def build(root=ROOT):
    styles, inventory = rows(root / STYLE), rows(root / CATALOG)
    paths = defaultdict(lambda: defaultdict(dict))
    events = set()
    usable = 0
    for row_id, row in enumerate(styles, start=1):
        event = EVENT.search(row["context"].strip())
        if not event:
            continue
        usable += 1
        name = event[1]
        events.add(name)
        for kind, color, source in mentions(row["completion"]):
            paths[name][(kind, color)].setdefault(row_id, source)

    products = defaultdict(list)
    for row in inventory:
        if row["Gender"] not in ("Men", "Women", "Unisex"):
            continue
        name = " ".join(row["ProductName"].split())
        kind = ENDINGS.get(name.lower().split()[-1])
        color = row["PrimaryColor"].strip().lower()
        if kind and color in COLORS:
            products[kind, color].append(dict(id=row["ProductID"], name=name,
                  price=int(row["Price"]), department=row["Gender"]))
    for values in products.values():
        values.sort(key=lambda p: (p['price'], p['id']))

    # One edge per request and attribute pair. Retain the source row and excerpt.
    links = {}
    for event in sorted(events):
        links[event] = [dict(kind=k, color=c, evidence=list(by_row.items()))
                        for (k, c), by_row in sorted(paths[event].items()) if (k, c) in products]
    graph = {"events": links, "products": {k+"|"+c: products[k, c] for k, c in sorted(products)},
             "aliases": ALIASES, "colors": COLORS}
    stats = dict(audit=audit(styles[:1000]), style_rows=len(styles), event_rows=usable,
                 excluded_rows=len(styles)-usable, occasions=len(events), catalog_rows=len(inventory),
                 indexed_products=sum(map(len, products.values())),
                 reachable_products=sum(len(products[key]) for key in set().union(*[set(v) for v in paths.values()])),
                 evidence_edges=sum(len(link["evidence"]) for links in graph["events"].values() for link in links),
                 sources={name: sha256((root/name).read_bytes()).hexdigest() for name in (STYLE, CATALOG)})
    return graph, stats
