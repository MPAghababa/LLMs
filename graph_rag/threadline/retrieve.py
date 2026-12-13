"""Typed retrieval and deterministic rendering with explicit source references."""
from dataclasses import dataclass, asdict
import json


@dataclass(frozen=True)
class Request:
    event: str
    kind: str
    color: str = ""
    department: str = ""
    ceiling: int | None = None


def search(graph, request: Request, limit=5):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Choose a limit from 1 to 100.")
    if request.event not in graph["events"] or request.kind not in graph["aliases"].values():
        raise ValueError("Choose a known occasion and category.")
    if request.color and request.color not in graph["colors"]:
        raise ValueError("Unknown primary colour.")
    if request.department not in ("", "Men", "Women", "Unisex"):
        raise ValueError("Unknown catalog department.")
    if request.ceiling is not None and (type(request.ceiling) is not int or request.ceiling < 0):
        raise ValueError("Use a nonnegative integer ceiling.")
    matches = []
    for edge in graph["events"][request.event]:
        if edge["kind"] != request.kind or (request.color and edge["color"] != request.color):
            continue
        for item in graph["products"][edge["kind"]+"|"+edge["color"]]:
            if request.department and item["department"] != request.department:
                continue
            if request.ceiling is not None and item["price"] > request.ceiling:
                continue
            matches.append(dict(product=item, kind=edge["kind"], color=edge["color"],
                                supports=len(edge["evidence"]), source=edge["evidence"][0]))
    matches.sort(key=lambda r: (-r["supports"], r["product"]["price"], r["product"]["id"]))
    return matches[:limit]


def explain(request, result):
    """Only include verified fields. Each result has its own trace."""
    item = result["product"]
    row, excerpt = result["source"]
    return (f'{item["name"]} [product {item["id"]}] matches {result["color"]} '
            f'{result["kind"]} for {request.event}. Style row {row} reads “{excerpt}”.')


def context(graph, request, limit=5):
    """Produce grounded records for a downstream generator without calling a service."""
    return json.dumps({"request": asdict(request), "evidence": search(graph, request, limit)},
                      ensure_ascii=False, indent=2)
