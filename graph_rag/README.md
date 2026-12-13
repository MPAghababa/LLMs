# How did beach sandals get to a conference?

I followed two paths through a fashion graph and landed on the same pair of brown sandals, product **10133463**. One path used a beach recommendation to answer a conference query.

If a test checks only the final product ID, both paths pass.

![Threadline route map. A follows a shared profile to the beach. B cites an independent conference record for the same sandals. C follows the original request to black oxfords.](routes.svg)

**Take the trip** · Open [threadline.html](threadline.html), click **Download raw file** and open the saved file in a browser. Switch on **Keep each request separate**. Then try **Search the graph** with your own filters. The snapshot runs locally without a server, API key or database.

<details>
<summary><strong>Why do the sandals survive when route A disappears?</strong></summary>

Records 340 and 613 share a profile description. In the [original Neo4j and LangChain notebook](querying_graph_db_with_Langchain_final_posted.ipynb), that text identifies a person node. The node links to occasions on one side and recommendations on the other. A traversal can enter through one request and leave through another.

| Record | Occasion | Wording in the style data |
| --- | --- | --- |
| 340 | Conference | Black leather oxfords |
| 613 | Beach | Brown leather sandals or loafers for a casual yet stylish vibe. |
| 405 | Conference | Brown leather gladiator sandals |

Record 405 gives brown sandals a separate route for a general conference search. To explain record 340 itself, only its own evidence qualifies. The catalog match verifies colour and category alone. It cannot establish that product 10133463 has gladiator straps.

</details>

### The join I would change

Give every request its own identity. Keep the occasion and the suggestions together on that record. A profile can still connect related requests without acting as the bridge between an occasion and its evidence.

In the notebook’s first 1,000 records, I reconstructed **47,629** possible pairs of raw context and recommendation fragment through shared profiles. **42,811** pair the fragment with a different context from its source. These are possible paths before filtering or limiting results. They do not measure errors seen by users.

The original notebook remains available above. [Threadline](threadline/graph.py) implements a separate offline retrieval layer. It returns the evidence a generator could use, with a deterministic explanation for inspection.

<details>
<summary><strong>Inspect the data, run a query or reproduce the audit</strong></summary>

Run from this directory with Python 3.10+ and the two CSV files already here. Python uses only the standard library.

```sh
python3 -m threadline conference sandals --color brown --limit 1
python3 -m threadline "job interview" shirt --department Men --format json
python3 -m threadline --format audit
python3 -m unittest discover -s tests -v
```

The [audit](audit.json) uses the original split on `Outfit ` and retains nonempty fragments, including formatting remnants. For each exact profile string, multiply its number of distinct raw contexts by its fragment count. Subtract one source association per fragment to count the crossed pairs. The figure describes the graph implied by those records. The map illustrates one possible traversal, not a recorded notebook output.

For the separate explorer, the extractor recognizes 31 occasions across 2,741 of 3,193 style records. It skips 452 records without a matching occasion ending. For each occasion, it collects distinct records mentioning a colour near an item, then matches catalog primary colour and a controlled list of product-name endings. Of 11,597 catalog rows, 4,278 enter the index and 3,947 are reachable through at least one occasion. This limited vocabulary can miss valid matches or misread descriptions.

[Ranking](threadline/retrieve.py) uses distinct supporting records for each occasion, colour and category, then ascending price and product ID. Department and maximum price are hard filters. A candidate carries its first supporting record and an excerpt. Record numbers start at 1 after the CSV header. The explorer uses these same rules and precomputed evidence. It makes no live model calls.

To rebuild the HTML, schematic and audit, run `python3 -m threadline.export`. To compare Python and browser rankings, optionally run `node tests/check_ranking.cjs` with Node.js 18+. Source hashes are in [audit.json](audit.json).

</details>
