# Steering financial explanations inside a transformer

**MP Aghababa, PhD** · Qwen2.5-1.5B-Instruct · Activation steering

[Notebook](finance_focused_LLM_steering.ipynb) · [PDF](finance_focused_LLM_steering.pdf) · [Python modules](steering/) · [Results](results/run.json) · [Response explorer](explorer.html)

I wanted to know whether a model could adjust its explanation for a retail investor, an analyst or a CFO while the reader’s question stayed exactly the same. I estimated an activation direction for each audience, then applied it during generation without updating the model weights.

![Sentence length and response length for all three audiences and the unmodified baseline.](results/sentence-length.svg)

Across five held-out prompts, **retail steering reduced mean sentence length from 23.9 to 19.7 words**. Responses stayed close to 100 words. The effect varied by audience. In two of the four examples with saved text, CFO steering produced exactly the same wording as the baseline after whitespace normalization.

## Inspect an example

> Explain commodity exposure.

| Condition | Opening words from the saved response |
| --- | --- |
| Baseline | Commodity exposure refers to how much an investor or company is exposed to changes in prices … |
| Analyst | Commodity exposure refers to how sensitive an asset or portfolio is to changes in the prices … |

[Open the explorer file](explorer.html), click **Download raw file** and open the saved HTML in a browser. Choose an audience and a topic to compare the text word by word. Try **CFO** with **floating-rate debt** to see a case where steering changed nothing. The explorer runs offline from the recorded outputs.

## Experimental design

```mermaid
flowchart TD
  A["20 finance topics × 3 audience prompts"] --> B["60 responses"]
  B --> C["Mean response-token states at 28 layers"]
  C --> D["Rank layers by audience separation"]
  D --> E["Layer 27 · 3 audience directions"]
  F["5 unseen topics with neutral prompts"] --> G["Baseline generation"]
  F --> H["Steered generation"]
  E --> H
  G --> I["Compare 20 responses across 4 conditions"]
  H --> I
```

**Fit.** For every audience and topic, I averaged 1,536-dimensional hidden states over the response tokens at each layer. For audience *a* at layer *l*, the direction points from the mean of all three audience centroids to the centroid for *a*, normalized to unit length.

**Select.** I divided the mean squared distance between audience centroids and their shared centre by the average squared distance of observations from their own centroid. Layer 27 had the highest separation score (0.485), followed by layer 19 (0.426). These zero-based indices describe this run. A high separation score alone does not establish the best intervention point.

**Intervene.** With a neutral prompt held fixed, I added three times the selected direction to the decoder block output at every position. All four conditions used greedy decoding and a 120-token limit. The original experiment estimates directions from returned hidden states and injects them at block outputs. Before transferring the procedure to another model, check where it applies normalization.

<details>
<summary><b>Inspect the measurements and their limits</b></summary>

| Mean per response | Baseline | Retail | Analyst | CFO |
| --- | ---: | ---: | ---: | ---: |
| Words | 101.4 | 99.8 | 100.6 | 99.8 |
| Sentences | 4.6 | 5.8 | 4.6 | 4.4 |
| Words per sentence | 23.90 | 19.70 | 22.47 | 24.06 |
| Retail vocabulary matches | 1.0 | 1.4 | 1.0 | 1.2 |
| Analyst vocabulary matches | 0.8 | 1.0 | 1.4 | 0.8 |
| CFO vocabulary matches | 0.6 | 0.6 | 0.8 | 0.8 |

The notebook counts matching substrings and estimates sentence boundaries from punctuation. It averages each response’s words-per-sentence ratio. Five prompts are enough to inspect individual cases, but too few to establish general audience fit. The test does not measure accuracy or comprehension. Some outputs stop mid-sentence. The saved text covers four topics. The fifth, net leverage, contributes to the aggregate metrics only.

</details>

## Verify the evidence without running the model

From this directory, use Python 3.10 or newer. The first command needs only the standard library. It reads saved cell outputs and checks the notebook digest, configuration, ten printed layer scores, summary and examples against the exported JSON.

```bash
python3 -m steering.evidence --check results/run.json
```

For the full CPU checks, install NumPy in a virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

| Module | Responsibility |
| --- | --- |
| [directions.py](steering/directions.py) | Fit centroid directions and rank layers from matched hidden-state arrays. |
| [intervention.py](steering/intervention.py) | Apply a temporary hook to an explicit decoder block and remove it on exit. |
| [evidence.py](steering/evidence.py) | Extract and verify saved notebook outputs without executing its code. |

The [tests](tests/test_steering.py) use small numerical fixtures and a tensor test double for hook behaviour. The accompanying modules are a refactoring of the method. The reported numbers come from the original notebook. Its cached hidden states and learned vectors are absent from this snapshot, so regenerating them requires the notebook and model.

<details>
<summary><b>Use the modules with hidden states from the notebook</b></summary>

Run this after extracting the three matched response tensors and preparing tokenized inputs in a local PyTorch session. Use a dedicated model instance because hooks affect all concurrent calls to that block.

```python
import numpy as np
import torch
from steering.directions import fit
from steering.intervention import steer

states = np.stack([x.detach().float().cpu().numpy()
                   for x in (retail_hiddens, analyst_hiddens, cfo_hiddens)])
result = fit(states)
direction = torch.from_numpy(result.vectors[0, result.layer])  # retail
block = model.model.layers[result.layer]
with torch.inference_mode(), steer(block, direction, strength=3.0):
    tokens = model.generate(**inputs, do_sample=False, max_new_tokens=120)
```

</details>
