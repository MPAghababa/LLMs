# Night Shift · Reproducing the decision

## Market snapshot

[market.py](nightshift/market.py) reads only the listing ID, city, room type and log price for the calculation. It checks IDs for duplicates and recovers rates with `exp(log_price)`, rounded to cents. The [snapshot](markets.json) contains counts, quartiles, medians and a SHA-256 digest of the source file. The 14,822 listings form 18 groups across six cities. Quartiles use linear interpolation at positions (N − 1) × p. The interface flags groups with fewer than 50 observations as small samples.

The original notebook uses a 100-row subset. Night Shift uses the full reduced CSV to set reference prices. No new training, model weights or services are required.

## Break-even comes first

Let b be the baseline nightly rate, n the assumed number of booked nights, and p the proposed rate. The minimum number of whole nights needed is

$$
N_{\min} = \left\lceil \frac{bn}{p}\right\rceil.
$$

If this exceeds 30, even full occupancy cannot match the baseline. This test uses integer cents. It needs no estimate of demand response.

## Response to a price change

Assume baseline occupancy n/30, with 1 ≤ n ≤ 29. Let k be the sensitivity of **booking odds** to price. Multiplying baseline odds by the price ratio raised to −k gives the following expected count.

$$
N_k(p) = \frac{30n}{n+(30-n)(p/b)^k}, \qquad R_k(p) = pN_k(p).
$$

Every curve returns n nights at b and stays between 0 and 30 for positive prices. With k = 0 the response is constant and the largest rate maximizes gross revenue. For positive k the price increase can be outweighed by lost nights. The model assumes a single rate for the month, ignores calendar effects and treats all available nights equally.

## Minimax regret

Let H be the strong response setting. The scenario set is K = {1, (1+H)/2, H}. The 81 rates in P span 70% to 150% of b in one percentage point increments, rounded half up to cents. The comparison maximizes gross revenue separately for each scenario before measuring regret.

$$
p^* \in \arg\min_{p\in P}\ \max_{k\in K}\left[\max_{u\in P} R_k(u)-R_k(p)\right].
$$

[policy.py](nightshift/policy.py) breaks exact ties by proximity of the percentage to 100, then by the smaller percentage. This guarantee covers only the three specified scenarios and the finite grid. None of the three k values is estimated from bookings.

## Run from the airbnb directory

Use Python 3.10 or newer. The command line reads the committed summaries and prints monetary results in cents. The second example proposes 110% of the baseline rate.

```sh
python3 -m nightshift
python3 -m nightshift --city SF --room "Private room" --nights 18 --pct 110 --high 5
```

With the original CSV present, rebuild the snapshot, illustration and offline page. The Python suite checks the baseline, bounds, rate rounding, capacity, minimax selection, input validation and deterministic rebuild.

```sh
python3 -m nightshift.build
python3 -m unittest discover -s tests -v
```

For an optional cross-language check, run `node tests/parity.cjs` with Node.js 18+ and Python 3.10+. It compares 18 market groups × 29 occupancy levels × 81 rates, plus 13 sensitivity settings for every market and occupancy level. The check compares break-even counts, the selected rate index and maximum regret. It does not evaluate forecast accuracy.

Edit [the browser code](web/app.js) and [the layout](web/page.html.in) before rebuilding. The single-file HTML is generated so a reviewer can open it without running a server.
