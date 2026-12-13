![The $500 Gap. Two illustrated elevations represent historical Ames sales #1299 and #524. Both carry the condition code Partial.](survey.svg)

[**Open the interactive search**](the-500-gap.html) · [Original PSO and semantic search notebook](RealEstateFinal.ipynb) · [Python search engine](ames/search.py)

On GitHub, open the HTML file, click **Download raw file**, then open the saved file locally. No installation or account is required.

## The first thing I’d check is the sale condition

Two Ames homes sold for less than $200,000 with more than 2,000 square feet, at least three bedrooms and an excellent kitchen. One had 5,642 square feet. The other had 4,676.

Both sales carry the code `Partial`. Switch on **Only sales coded Normal**. The shortlist disappears.

If the bedrooms, kitchen and sale condition are fixed, which requirement would you change?

| Keep | Change | First qualifying sale |
| --- | --- | --- |
| $200,000 budget | Lower the area minimum by 174 sq ft | #483 · $155,000 · 1,826 sq ft |
| 2,000 sq ft minimum | Raise the budget by $500 | #1174 · $200,500 · 3,086 sq ft |

Try $200,499. You still get zero matches.

With **4 beds + 2,500 sq ft**, four trade-offs survive, including two that change both limits. The search shows each option with its source ID. The person searching decides which change to accept.

## What the query rewrite taught me

In the [original notebook](RealEstateFinal.ipynb), FLAN-T5 rewrites a request, particle swarm optimization (PSO) adds weighted phrases, and Chroma retrieves property descriptions embedded with MPNet.

I asked for a high-quality kitchen. All three saved results had the kitchen grade `TA`. If “high-quality” means `Gd` or `Ex`, **41 of the 100 records** in the experiment met that criterion. This example checks only the kitchen requirement.

The optimizer could vary every weight between 10 and 20. Each phrase entered the rewrite whenever its weight exceeded 0.1. That meant all nine phrases were always included, even when the request said nothing about a garage or pool. **Inspect the PSO rewrite** in the demo to see the exact text and saved results.

For the companion I separated explicit limits from subjective language. With 1,460 records, an exact scan is inexpensive and lets me verify every suggested change against the data. The offline search uses structured fields. Its replay reads saved notebook output without rerunning the models.

<details>
<summary><strong>How the search proves a change is minimal</strong></summary>

For each sale that passes the fixed filters, calculate the two shortfalls.

- Extra budget = max(0, sale price − budget)
- Area given up = max(0, minimum area − living area)

A sale with two zeroes is an exact match. If none exists, sort the shortfalls by increasing extra budget, then increasing area given up. Keep a pair when its area shortfall improves on every earlier pair. Group ties so no source ID is lost.

This produces the Pareto frontier in O(n log n) time. A discarded change always has an alternative requiring no more money and no more space given up, with a strict improvement in at least one. No exchange rate between dollars and square feet is assumed.

If nothing passes the fixed filters, the tool says so. Relaxing the budget and area alone cannot solve that case.

</details>

<details>
<summary><strong>Reproduce the search and inspect the tests</strong></summary>

From this directory with Python 3.10+ and the two original source files, run

```sh
python3 -m ames --normal
python3 -m ames --normal --budget 200499
python3 -m ames --normal --budget 200500
python3 -m ames --normal --beds 4 --area 2500
python3 -m unittest discover -s tests -v
```

[The tests](tests/test_search.py) check the exact boundaries, tied edits, fixed filters, the empty pool, the notebook replay and reproducible builds. A separate pairwise dominance calculation checks the sorted sweep.

To regenerate the standalone HTML after editing [the browser engine](web/engine.js), [interface](web/app.js) or [layout](web/page.html.in), run `python3 -m ames.build`. The [builder](ames/build.py) reads the original CSV and notebook. For an optional comparison of the Python and JavaScript implementations across 1,200 briefs, run `node tests/parity.cjs` with Node.js 18+.

</details>

Data come from [the archived Ames CSV](ames_real_estate.csv), covering sales from 2006 to 2010. Area and bedrooms refer to above-ground figures. The illustrations are schematic. Sale codes are reproduced as recorded. The examples concern historical data and do not estimate current home values.
