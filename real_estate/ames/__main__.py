import argparse
from dataclasses import asdict
import json
from .source import records
from .search import search, Brief, KITCHEN


def main():
    parser = argparse.ArgumentParser(description="Find exact matches or minimal edits to an Ames search.")
    parser.add_argument("--budget", type=int, default=200000)
    parser.add_argument("--area", type=int, default=2000)
    parser.add_argument("--beds", type=int, default=3)
    parser.add_argument("--kitchen", choices=KITCHEN, default="Ex")
    parser.add_argument("--normal", action="store_true", help="Require SaleCondition = Normal")
    try:
        brief = Brief(**vars(parser.parse_args()))
        _, sales = records()
        print(json.dumps({"brief": asdict(brief), **asdict(search(sales, brief))}, indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
