![Night Shift. Four nights to spare. At $160 for 20 nights or $200 for 16 nights, gross revenue is $3,200.](four-nights.svg)

**[Interactive simulator](night-shift.html)** · [Original pricing notebook](AirbnbPricing_final.ipynb) · [Decision model](nightshift/policy.py)

To try it, open **Interactive simulator**, click **Download raw file** in GitHub and open the saved file in a browser. Everything runs offline.

## Would I raise the rate to $200?

I’d want to know whether I could still book a sixteenth night.

The historical median for 3,248 entire homes and apartments in New York City was **$160**. Assume I can book 20 nights in a 30-night month. At $200 I can give up four nights and still earn $3,200. Lose a fifth and I’m down $200.

That gives me a threshold I can defend before I make any assumptions about demand.

### Three ways the same proposal can play out

All three scenarios start at 20 nights for $160. They differ only in how sharply booking odds fall as the rate rises.

| Guest response | Expected nights at $200 | Expected gross | Change from $3,200 |
| --- | ---: | ---: | ---: |
| Low | 18.46 | $3,692 | +$492 |
| Middle | 16.01 | $3,203 | +$3 |
| High | 13.51 | $2,702 | −$498 |

The middle estimate barely clears the threshold. **Which rate would I choose if I couldn’t tell which response to trust?**

I priced each scenario at 81 rates. For each rate I measured how much revenue I’d leave on the table compared with the best choice for that scenario. The rate with the smallest worst-case shortfall is **$195.20** under these assumptions. That reduces the largest shortfall from $551.04 to $477.02.

Try moving the **Strongest response** slider. The decision can move even when every historical listing stays the same.

> The data contain asking prices and reviews. Occupancy and price response are hypothetical. These figures compare simulated monthly gross revenue before costs. A live pricing decision would need availability, offered rates and booking outcomes.

### From the notebook to the decision rule

The [original experiment](AirbnbPricing_final.ipynb) combines ModernBERT retrieval, a demand proxy based on review counts, a PPO environment and a rule-based quote. In the environment, the price action changes the rate while the occupancy term stays fixed for that listing. For positive occupancy, the largest allowed multiplier therefore earns the largest immediate reward. The quote function computes a PPO price and returns the fuzzy engine’s adjustment.

I built Night Shift to isolate the economic assumption behind the reward. The [math and reproduction notes](METHOD.md) show exactly how a change in price affects booking odds, how to re-run the calculation and how to verify both implementations.
