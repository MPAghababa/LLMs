"""Inspect a proposal using the packaged market summaries."""
import argparse
import json
from .market import ROOT
from .policy import GRID, hurdle, solve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", default="NYC")
    parser.add_argument("--room", default="Entire home/apt")
    parser.add_argument("--nights", type=int, default=20)
    parser.add_argument("--pct", type=int, default=125, help="Percent of the baseline rate")
    parser.add_argument("--high", type=float, default=4)
    args = parser.parse_args()
    data = json.loads((ROOT / "markets.json").read_text(encoding="utf-8"))
    market = next((m for m in data["markets"] if m["city"] == args.city and m["room"] == args.room), None)
    if market is None:
        parser.error("Unknown city or room. See markets.json for supported combinations.")
    rate = market["rate"]
    try:
        check = hurdle(rate, args.nights, args.pct)
        plan = solve(rate, args.nights, args.high)
    except ValueError as exc:
        parser.error(str(exc))
    choice = plan["chosen"]
    proposal = GRID.index(args.pct)
    print(json.dumps(dict(market=market, baseline_nights=args.nights, proposal=check,
        scenario_k=[s["k"] for s in plan["scenarios"]],
        proposal_expected_gross_cents=[round(s["revenue"][proposal]) for s in plan["scenarios"]],
        proposal_max_regret_cents=round(plan["losses"][proposal]),
        minimax_price_cents=plan["prices"][choice], minimax_pct=GRID[choice],
        minimax_regret_cents=round(plan["losses"][choice])), indent=2))


if __name__ == "__main__":
    main()
