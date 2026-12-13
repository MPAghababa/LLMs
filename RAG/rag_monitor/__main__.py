"""Score local JSON traces and write a machine-readable report."""
import argparse
import json
from pathlib import Path
from .monitor import report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", type=Path, help="JSON array of paired trace records")
    parser.add_argument("--threshold", type=float, default=0.65)
    args = parser.parse_args()
    try:
        rows = json.loads(args.traces.read_text(encoding="utf-8"))
        print(json.dumps(report(rows, args.threshold), indent=2, allow_nan=False))
    except (OSError, TypeError, ValueError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
