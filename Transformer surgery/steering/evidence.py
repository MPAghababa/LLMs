"""Read archived notebook outputs as data. Never execute notebook cells."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

DEFAULT = Path(__file__).resolve().parents[1] / "finance_focused_LLM_steering.ipynb"
MODES = ("base", "retail", "analyst", "cfo")
METRICS = ("words", "sentences", "words_per_sentence", "retail_hits",
           "analyst_hits", "cfo_hits")


def saved_text(cells, marker):
    matches = [cell for cell in cells if marker in "".join(cell["source"])]
    if len(matches) != 1:
        raise ValueError(f"Expected one cell containing {marker!r}.")
    parts = []
    for output in matches[0].get("outputs", []):
        parts.extend(output.get("text", output.get("data", {}).get("text/plain", [])))
    return "".join(parts)


def extract(source: bytes) -> dict:
    """Extract the data printed in the original finance experiment."""
    cells = json.loads(source)["cells"]
    config = saved_text(cells, 'print("MODEL_NAME:"')
    settings = dict(line.split(": ", 1) for line in config.strip().splitlines())
    prompt_text = saved_text(cells, "eval_prompts = [")
    prompts = ast.literal_eval(prompt_text)
    sizes = saved_text(cells, 'print("retail_hiddens:"')
    shape = re.search(r"retail_hiddens: \((\d+), (\d+), (\d+)\)", sizes)
    if not shape or not isinstance(prompts, list):
        raise ValueError("Incomplete hidden-state or prompt metadata.")
    topics, layers, width = map(int, shape.groups())
    if topics != int(settings["DATASET_SIZE"]) or len(prompts) != int(settings["TEST_SIZE"]):
        raise ValueError("Saved sample sizes disagree with configuration.")
    table = saved_text(cells, "summary_df.round(4)")
    # Pandas wrapped the two rightmost columns into a separate table.
    rows = {key: [] for key in MODES}
    for line in table.splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            mode = MODES[int(fields[0])]
            values = fields[1:]
            if values[0] == mode:
                values = values[1:]
            rows[mode].extend(map(float, values))
    metrics = {key: dict(zip(METRICS, values, strict=True)) for key, values in rows.items()}
    ranking = saved_text(cells, "layer_df.head(10)")
    scores = [{"layer": int(idx), "score": float(value)}
              for idx, value in re.findall(r"^\s*\d+\s+(\d+)\s+(\d+\.\d+)", ranking, re.M)]
    if len(scores) != 10 or len({r["layer"] for r in scores}) != 10:
        raise ValueError("Expected the ten printed layer scores.")
    examples = []
    display = saved_text(cells, "range(min(4, len(eval_df)))")
    for section in re.split(r"={30,}\nPROMPT: ", display)[1:]:
        prompt, *outputs = re.split(r"\n+(?:BASE|RETAIL STEERED|ANALYST STEERED|CFO STEERED):\n+", section)
        texts = [" ".join(text.split()) for text in outputs]
        if prompt not in prompts or not all(texts):
            raise ValueError("Incomplete example or prompt mismatch.")
        examples.append({"prompt": prompt, "texts": dict(zip(MODES, texts, strict=True))})
    if len(examples) != 4 or [r["prompt"] for r in examples] != prompts[:4]:
        raise ValueError("Expected four printed examples in prompt order.")
    alpha_cell = next("".join(c["source"]) for c in cells if "DEFAULT_ALPHA =" in "".join(c["source"]))
    alpha = float(re.search(r"^DEFAULT_ALPHA = ([\d.]+)", alpha_cell, re.M)[1])
    return {"sha256": hashlib.sha256(source).hexdigest(), "model": settings["MODEL_NAME"],
            "fit_topics": topics, "layers": layers, "hidden_width": width, "strength": alpha,
            "prompts": prompts, "summary": metrics, "top_layers": scores, "examples": examples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notebook", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--check", type=Path, help="Compare with an exported JSON file.")
    args = parser.parse_args()
    data = extract(args.notebook.read_bytes())
    if args.check:
        reference = json.loads(args.check.read_text(encoding="utf-8"))
        if reference != data:
            raise SystemExit("Evidence mismatch. Inspect the notebook revision and outputs.")
        print("Verified notebook digest, configuration, layer ranking, metrics and excerpts.")
    else:
        print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
