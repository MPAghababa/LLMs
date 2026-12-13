"""Rebuild the three static assets using only the Python standard library."""
import argparse
from pathlib import Path
import json
from .market import ROOT, SOURCE, summarize
from .art import cover


def build(source=SOURCE, out=ROOT):
    data = summarize(source)
    nyc = next(m for m in data["markets"] if m["city"] == "NYC" and m["room"] == "Entire home/apt")
    data_json = json.dumps(data, indent=2) + "\n"
    web = ROOT / "web"
    script = (web / "app.js").read_text(encoding="utf-8")
    html = (web / "page.html.in").read_text(encoding="utf-8").replace("__SCRIPT__", script)
    html = html.replace("__DATA__", data_json.replace("<", "\\u003c"))
    out.mkdir(parents=True, exist_ok=True)
    for filename, value in (("markets.json", data_json), ("night-shift.html", html),
                            ("four-nights.svg", cover(nyc["rate"]))):
        (out / filename).write_text(value, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args()
    build(args.source, args.out)
