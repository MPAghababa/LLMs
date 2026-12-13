# Language models and decision systems

[MP Aghababa, PhD](https://github.com/MPAghababa) · [LinkedIn](https://www.linkedin.com/in/mpaghababa/)

Six research notebooks on how models explain, retrieve, rank and act on information. Each link opens the original work, including the code and saved outputs.

## Inside a transformer

**Can the same prompt produce different explanations for a retail investor, an analyst and a CFO?**

[Explore the project](Transformer%20surgery/) · [Notebook](Transformer%20surgery/finance_focused_LLM_steering.ipynb) · [PDF](Transformer%20surgery/finance_focused_LLM_steering.pdf)· 

I used Qwen2.5-1.5B-Instruct to generate explanations of 20 finance topics for three audiences. I measured how strongly the hidden states separated those audiences at each layer. Layer 27 scored highest in this run. I then added an audience-specific vector during generation and compared responses to five held-out prompts.

| Mean per response | Baseline | Retail investor | Analyst | CFO |
| --- | ---: | ---: | ---: | ---: |
| Words | 101.4 | 99.8 | 100.6 | 99.8 |
| Words per sentence | 23.9 | 19.7 | 22.5 | 24.1 |
| Analyst vocabulary matches | 0.8 | 1.0 | 1.4 | 0.8 |

The retail version used shorter sentences while keeping roughly the same word count. These five prompts give an initial measure of style. Factual accuracy and usefulness to each audience need separate evaluation.

## When the retrieved evidence changes

[Open the RAG integrity experiment](RAG/RAG_Poisoning_Final.ipynb)

Three recurring questions about refunds, shipping and warranties act as probes. The notebook tracks which document chunks enter or leave the results, measures how much the answers change and traces the changes back to individual chunks.

1. Record the baseline answers and retrieved passages.
2. Introduce a controlled document change and compare both retrieval and answer drift.
3. Quarantine suspect passages and run the same questions again.

**Evaluation boundary.** The simulation uses known document labels in its alert logic. Its reported metrics describe this controlled scenario. An independent detection benchmark would reserve those labels for scoring alone.

## Retrieval, ranking and pricing

| Notebook | What to inspect |
| --- | --- |
| [Graph-based product search](graph_rag/querying_graph_db_with_Langchain_final_posted.ipynb) | Follow a request from occasion and clothing preferences through Neo4j queries to catalog matches. |
| [Two-tower recommendation](two_tower/Two_Tower_Final.ipynb) | Compare graph-based user and item representations during training with the separate query network used for ranking. |
| [Rental pricing](airbnb/AirbnbPricing_final.ipynb) | Inspect how listing text and structured features feed a simulated pricing policy. Review counts serve as a demand proxy. |
| [Property search](real_estate/RealEstateFinal.ipynb) | Trace how particle swarm optimization rewrites a search query before vector retrieval over Ames housing data. |

## Running the notebooks

Open a notebook to inspect the saved examples. To rerun it, use a fresh Python environment and follow its setup cells. Dependencies differ across projects. The graph examples require Neo4j and a model provider. Supply credentials in your own environment and keep them out of saved outputs.

## AI learning guides

Short, role-specific study plans for [managers](AI%20Roadmap/Managers_final.pdf), [finance](AI%20Roadmap/Finance_final.pdf), [HR](AI%20Roadmap/HR_final.pdf), [marketing](AI%20Roadmap/Marketing_final.pdf) and [supply chain](AI%20Roadmap/Supply_final.pdf).
