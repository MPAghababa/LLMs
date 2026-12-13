# Where the ranking changes

The original [notebook](Two_Tower_Final.ipynb) computes graph item features at query time, then takes its top results from a separate Q-network. Its example adds two transitions to a fresh buffer while training requires four. The standalone implementation replaces this inference path with a direct score from two trained encoders. The notebook remains available for comparison.

## What one training example looks like

Imagine a reviewer who liked A and B before July. They rate C five stars in August. Other reviewers had already written about C by July. For this training window:

- The user tower sees the reviewer’s earlier positive review texts for A and B.
- The business tower sees reviews of C from before July. It never receives that August review in this example.
- C is the positive. Sample 31 distinct businesses excluding previously reviewed places and other known positives for that reviewer in the current window. These alternatives are unobserved and may include places the reviewer would like.

Semiannual snapshots produce 428 training pairs. The text vocabulary, inverse document frequencies and 64-dimensional SVD basis are fitted once on all 6,923 pre-cutoff reviews. They are shared across training windows, so only the **outer** split is a strict out-of-time evaluation. The test period contributes no text, fitted features or training edges. Results use one fixed seed (42), one split and no validation search.

## Two towers, one score

Each review is a normalized word TF-IDF vector. Pool reviews by reviewer (four or five stars) or by business (all ratings) and normalize again. Project the pooled vectors into the shared 64-dimensional text basis. Each tower learns its own 64 × 32 matrix.

```text
user = normalize(tanh(profile × W_user))
item = normalize(tanh(business × W_item))
score = dot(user, item)
```

The loss is negative log probability of the observed positive under a softmax over 32 scores. Temperature is 0.2. Mini-batch Adam runs for ten epochs at a learning rate of 0.008 with up to 64 examples per batch. Both matrices receive gradients. The tests check the derivatives numerically. The saved [run](assets/benchmark.json) includes the input digest, sample counts and training losses.

## The two decisions

**Returning reviewer.** Every user with earlier positive history and at least one eligible later positive is evaluated once. The catalog contains 3,200 businesses that appeared before the split. Every ranking excludes the reviewer’s earlier interactions, including low ratings. The four- and five-star reviews from 1 January 2012 onward provide binary relevance. The file has one row per reviewer–business pair.

Popularity counts historical positive reviews. Text ranks TF-IDF cosine similarity. Full retrieval compares normalized tower embeddings. The blend gives both scores equal weight. Reranking uses learned scores on the best 25 unseen text matches. Ties retain catalog order for full retrieval and text rank for reranking. Reranking was added after inspecting the first results and is exploratory.

Each metric averages across reviewers with equal weight. Recall@10 is the fraction of a reviewer’s relevant businesses found in the top ten. NDCG@10 rewards earlier hits using a logarithmic discount normalized by the best possible ranking for that reviewer. Hit counts ignore position and additional hits. Equal hit counts can therefore hide differences in ranking quality.

**New preference.** The demo defines 12 editable keyword groups in [export.py](shortlist/export.py). A single choice or the normalized sum of two choices substitutes for a history. The browser uses a Gram matrix, projected query weights and precomputed item vectors. The default two lists use the same top 25 lexical candidates. The full-catalog switch shows unrestricted rankings. The export includes rounded vector values and a restricted set of descriptor words. It omits raw review text, individual histories, original user IDs and business names. Business numbers are local to this dataset.

## What I would check before shipping

The data includes businesses outside food service. A review containing “coffee” can describe a hair salon. Keyword matches do not confirm menu items, dietary suitability, current availability or location. A live service would need verified business categories and a current catalog. Only a fraction of future positive reviews are eligible here, so these results cannot establish performance for new users or new businesses. A larger test should repeat the time split and measure cold-start coverage.

To compare browser and Python rankings after changing the encoders, install Node.js 20+ alongside the Python environment and run the following in this directory.

```bash
python3 -m shortlist.export --out check.html --reference expected.json
node tests/check-browser.cjs check.html expected.json
```

This checks scoring parity for every choice. It does not test browser layout.
