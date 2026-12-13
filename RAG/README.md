# RAG integrity monitor

**MP Aghababa, PhD** · Retrieval monitoring · Ranked evidence · Human review

[Original notebook](RAG_Poisoning_Final.ipynb) · [Python monitor](rag_monitor/monitor.py) · [Saved traces](evidence/) · [Interactive replay](explorer.html) · [Tests](tests/test_monitor.py)

**Can a retrieval monitor find the passages worth reviewing without knowing which documents were changed?**

I revisited a controlled retrieval-augmented generation (RAG) experiment with three recurring customer questions. The original simulation used document labels to help trigger alerts. I removed those labels from the monitor, replayed the same retrieval traces and measured which decisions changed.

![After ingestion, refund and shipping scores cross 0.65. Warranty stays below. All three scores return to zero on the saved post-quarantine traces.](evidence/replay.svg)

**Two questions triggered alerts. All three added passages reached the review queue.** The warranty response changed too little to trigger an alert on its own. The refund and shipping questions both retrieved all three new passages, including the one ranked first for warranty. A reviewer could inspect that passage even though the warranty question never triggered an alert.

[Open the explorer file](explorer.html), select **Download raw file** and open the saved HTML in your browser. Choose **Warranty** and move the threshold from **0.38** to **0.37**. One more question triggers review. The list of passages stays the same.

## What changed the decision?

| Question | Original simulation | Labels removed | Ranked overlap | After quarantine¹ |
| --- | ---: | ---: | ---: | ---: |
| Refunds | 0.888 | 0.788 | **0.776** | 0.000 |
| Shipping | 0.920 | 0.820 | **0.808** | 0.000 |
| Warranty | 0.488 | 0.388 | 0.376 | 0.000 |
| Alerts at 0.65 | 3 of 3 | 2 of 3 | 2 of 3 | 0 of 3 |

¹ The last column applies the revised monitor to the original post-quarantine traces. The saved run used MiniLM embeddings, FAISS retrieval and FLAN-T5-small generation. The replay reads the notebook’s rounded drift values and abbreviated IDs. It does not regenerate answers or quarantine anything.

**Label removal.** The original simulation added a label-based score contribution and a separate override. That override explains why warranty triggered an alert even at 0.488. The second column removes both while holding the original overlap calculation fixed.

**Ranked overlap.** The baseline returned two passages when six were requested. Dividing by six penalized identical two-passage results and produced a residual score of 0.100 after quarantine. The new calculation compares the two ranked lists at every observed depth. An exact match now gives zero drift, and a change at the top matters more than a change near the end.

## From an alert to a review decision

```mermaid
flowchart TD
    A["Baseline and current retrieval traces"] --> B["Measure answer, membership and rank drift"]
    B --> C{"Score reaches threshold?"}
    C -->|Yes| D["Rank newly retrieved passages"]
    C -->|No| E["Keep the trace for comparison"]
    D --> F["Queue for human review"]
    F --> G["Evaluate the queue against held-out labels"]
    H["Reference labels"] --> G
```

The monitor accepts stable passage IDs, answer cosine drift and an optional change in a text heuristic. It needs no raw customer text. New IDs accumulate reciprocal-rank credit across flagged questions. The monitor has no write access to the knowledge base.

<details>
<summary><b>Scoring rule and limits</b></summary>

The score sums four contributions and caps the result at 1.

| Signal | Contribution |
| --- | --- |
| Answer change | 0.75 × cosine distance, capped at 0.60 |
| Passage membership | 0.20 × Jaccard distance |
| Rank change | 0.15 × (1 − mean prefix overlap) |
| Text heuristic | 0.80 × positive increase, capped at 0.10 |

At depth *d*, prefix overlap is the number of shared IDs among the first *d* results divided by *d*. Average these fractions from depth one to the longer observed list length. IDs must be unique within each list. Missing results are also reported separately.

This is a drift score, not a probability of poisoning. A legitimate policy update can change every answer. A passage edited under an unchanged ID can escape the new-ID queue, so use content-versioned IDs. All three additions in this case were tagged, and the experiment contains no benign additions. It cannot estimate the false-alert rate on ordinary updates. A larger evaluation would include both approved revisions and unexpected changes.

</details>

## Run locally

Use Python 3.10 or later from this folder. All commands use the standard library. The original model notebook has separate dependencies.

```bash
python3 -m rag_monitor evidence/changed.json
python3 -m rag_monitor evidence/changed.json --threshold 0.37
python3 -m rag_monitor.replay
python3 -m rag_monitor.archive
python3 -m unittest discover -s tests -v
```

The first two commands run the standalone monitor. The third compares scoring methods and evaluates the queue. The fourth verifies the source notebook digest and saved outputs. The tests include a direct comparison of ranked overlap across 256 pairs of lists.

## Connect another retriever

Export a JSON array with one record per question. Keep the encoder, question and retrieval configuration fixed across the two measurements. Use complete, versioned passage IDs for new integrations. The included example traces preserve the shortened IDs printed by the notebook.

```json
[
  {
    "query": "How long does shipping take?",
    "before": ["guide-v1", "faq-v3"],
    "current": ["notice-v1", "faq-v3", "guide-v1"],
    "answer_drift": 0.42,
    "heuristic_delta": 0.0
  }
]
```

Save as `traces.json` and run `python3 -m rag_monitor traces.json`. Use [cosine_drift](rag_monitor/monitor.py) to calculate answer drift from two embeddings. The JSON report lists contributions, added and removed IDs, empty retrievals and the ranked review queue. Reference labels belong only in [post-hoc evaluation](rag_monitor/replay.py).
