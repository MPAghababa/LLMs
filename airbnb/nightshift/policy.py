"""Finite-action pricing under demand uncertainty. All money is in cents."""
from math import isfinite

HORIZON = 30
GRID = range(70, 151)


def validate(rate, nights, pct):
    if type(rate) is not int or rate < 1:
        raise ValueError("Rate must be a positive integer in cents.")
    if type(nights) is not int or not 1 <= nights < HORIZON:
        raise ValueError("Use 1 to 29 baseline nights.")
    if type(pct) is not int or pct not in GRID:
        raise ValueError("Choose an integer rate index between 70 and 150.")


def quote(rate, pct):
    return (rate * pct + 50) // 100


def hurdle(rate, nights, pct):
    """Fewest whole nights at the proposed rate to match baseline gross revenue."""
    validate(rate, nights, pct)
    price = quote(rate, pct)
    revenue = rate * nights
    required = (revenue + price - 1) // price
    return dict(price=price, baseline=revenue, required=required,
                feasible=required <= HORIZON, difference=nights-required)


def expected_nights(nights, ratio, sensitivity):
    # Odds relative to baseline scale by ratio ** -sensitivity.
    return HORIZON * nights / (nights + (HORIZON - nights) * ratio ** sensitivity)


def solve(rate, nights=20, high=4):
    """Minimize the largest dollar regret across three explicit response curves."""
    validate(rate, nights, 100)
    if type(high) not in (int, float) or not isfinite(high) or not 2 <= high <= 8:
        raise ValueError("Strong sensitivity must be between 2 and 8.")
    prices = [quote(rate, p) for p in GRID]
    scenarios = []
    for k in (1, (1 + high)/2, high):
        revenue = [price * expected_nights(nights, price/rate, k) for price in prices]
        best = max(revenue)
        scenarios.append(dict(k=k, revenue=revenue, bestIndex=revenue.index(best)))
    losses = [max(max(s["revenue"]) - s["revenue"][i] for s in scenarios)
              for i in range(len(prices))]
    chosen = min(range(len(prices)), key=lambda i: (losses[i], abs(GRID[i]-100), GRID[i]))
    return dict(prices=prices, scenarios=scenarios, losses=losses, chosen=chosen)
