import argparse
import json
from .graph import build
from .retrieve import Request, context, explain, search


def main():
    parser = argparse.ArgumentParser(description="Trace a style request into the catalog.")
    parser.add_argument("event", nargs="?", default="conference")
    parser.add_argument("kind", nargs="?", default="oxfords")
    parser.add_argument("--color", default="")
    parser.add_argument("--department", default="", choices=["Men", "Women", "Unisex"])
    parser.add_argument("--ceiling", type=int)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--format", choices=["text", "json", "audit"], default="text")
    args = parser.parse_args()
    graph, stats = build()
    if args.format == "audit":
        print(json.dumps(stats, indent=2))
        return
    req = Request(args.event, args.kind, args.color, args.department, args.ceiling)
    try:
        if args.format == "json":
            print(context(graph, req, args.limit))
        else:
            results = search(graph, req, args.limit)
            for result in results:
                print(explain(req, result))
            if not results:
                print("No supported match for this combination.")
    except ValueError as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
