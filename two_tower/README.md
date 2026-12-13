# Off Menu

[![Brunch taste test. List A and list B disagree on the first pick and both include business 2108.](assets/taste-test.svg)](taste-test.html)

**Pick a list before you look at the model.** Both lists start with the same 25 businesses. Each line shows words from historical reviews. The number identifies the business, so you can follow it between lists.

<details>
<summary><b>Reveal the two rankers behind the brunch example</b></summary>

**A uses two learned towers.** One encodes your preferences and the other encodes a business. Their dot product puts business 2056 first. **B uses TF-IDF cosine similarity** and favours business 0914. The two rankers share business 2108 in their top three.

The interactive version shuffles the sides each round. It also lets you remove the candidate filter. Try it with burgers and see which places move to the top.

</details>

[Open the taste test](taste-test.html) and click **Download raw file**. Double-click the saved HTML, choose one or two cravings and vote. The browser runs the ranking locally. The vote stays on your device.

## Would I deploy the learned ranker?

I’d keep the text ranker for explicit requests. On this sample, the extra model earned no additional top-ten hits over text matching when both used the same shortlist. For recommendations based on review history alone, I’d start with popularity.

I split 10,000 Yelp reviews at 1 January 2012. For each of 192 eligible returning reviewers, I hid their later reviews and ranked the businesses they had yet to review. A hit means the top ten contained at least one business the reviewer later rated four or five stars.

| Method | Reviewers with a hit | Recall@10 | NDCG@10 |
| --- | ---: | ---: | ---: |
| Popularity | **9 / 192** | **3.43%** | **0.0220** |
| Text similarity | 6 / 192 | 1.95% | 0.0119 |
| Learned towers over 25 text matches | 6 / 192 | 2.00% | 0.0090 |
| Learned towers over the full eligible catalog | 2 / 192 | 0.78% | 0.0040 |
| Equal blend of text and learned scores | 2 / 192 | 0.78% | 0.0039 |

Only 235 of 2,100 later positive reviews had both an eligible reviewer and a previously observed business. These small counts limit the conclusion. The benchmark measures later reviews. The blind vote explores how rankings look for a new preference profile. They answer different questions.

[Experiment design and limitations](METHOD.md) · [Machine-readable results](assets/benchmark.json) · [Original notebook](Two_Tower_Final.ipynb)

## Follow a score through the code

1. [Build dated profiles](shortlist/data.py) from a reviewer’s past favourites and the earlier reviews of each business.
2. [Train two encoders](shortlist/model.py) to score an observed positive above 31 sampled alternatives.
3. [Rank unseen businesses](shortlist/evaluate.py) and compare the result with simple baselines.
4. [Export the fitted model](shortlist/export.py) so the browser can score all 78 preference combinations locally.

The original notebook explores graph neural networks, language models and reinforcement learning. This CPU implementation isolates retrieval. Both learned encoders participate in the final score. A [regression test](tests/test_retrieval.py) changes only the item tower and checks that the ranking changes.

## Reproduce locally

From this folder on macOS or Linux, using Python 3.12 and the adjacent [review data](yelp.csv):

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 -m shortlist.run
python3 -m shortlist.export --out local-taste-test.html
```

[MP Aghababa, PhD](https://github.com/MPAghababa) · [More projects](../)
