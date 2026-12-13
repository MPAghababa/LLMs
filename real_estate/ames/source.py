"""Read local data and recover a small, verifiable example from saved cell output."""
import csv
import json
from pathlib import Path
import re
from .search import Sale, KITCHEN

ROOT = Path(__file__).resolve().parents[1]
DATA = "ames_real_estate.csv"
NOTEBOOK = "RealEstateFinal.ipynb"


def records(root=ROOT):
    with (root/DATA).open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    sales = [Sale(int(row["Id"]), int(row["SalePrice"]), int(row["GrLivArea"]),
                  int(row["BedroomAbvGr"]), row["KitchenQual"],
                  row["SaleCondition"], int(row["YrSold"])) for row in rows]
    if not sales or len({s.id for s in sales}) != len(sales):
        raise ValueError("Expected distinct Ames IDs.")
    if any(s.price <= 0 or s.area <= 0 or s.beds < 0 or s.kitchen not in KITCHEN
           or not s.condition for s in sales):
        raise ValueError("Unexpected sale attributes.")
    return rows, sales


def replay(root, rows):
    notebook = json.loads((root/NOTEBOOK).read_text(encoding="utf-8"))
    cell = next(c for c in notebook["cells"] if "test_query_1 =" in "".join(c["source"]))
    result = "".join("".join(o.get("text", [])) for o in cell["outputs"])
    query = re.search(r"Processed Query from LLM: (.+)", result)[1]
    rewrite = re.search(r"Optimized Query with PSO: (.+)", result)[1]
    descriptions = re.findall(r"Description: (.+)", result)
    sample = rows[:100]
    ids = []
    for desc in descriptions:
        options = [int(r["Id"]) for r in sample if desc == (
            f"Property in {r['Neighborhood']} built in {r['YearBuilt']}, "
            f"featuring {r['GrLivArea']} sq ft of living space, "
            f"{r['BedroomAbvGr']} bedrooms, and a kitchen rated {r['KitchenQual']}.")]
        if len(options) != 1:
            raise ValueError("Saved description could not be resolved uniquely.")
        ids.append(options[0])
    if len(ids) != 3 or not rewrite.startswith(query):
        raise ValueError("Saved notebook example changed. Check the replay.")
    return dict(query=query, suffix=rewrite[len(query):].lstrip(", "), ids=ids,
                sample=len(sample), good=sum(r["KitchenQual"] in ("Ex","Gd") for r in sample))
