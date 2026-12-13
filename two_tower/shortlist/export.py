"""Pack a fixed-vocabulary, browser-native version of the fitted rankers."""
import argparse
import itertools
import json
from pathlib import Path
import numpy as np
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits

from .data import ROOT
from .model import encode
from .run import experiment

# Each choice is an equal-weight synthetic preference, independent of test users.
TASTES = {
    "Pizza": "pizza crust pepperoni",
    "Tacos": "tacos taco salsa tortilla",
    "Sushi": "sushi sashimi rolls nigiri",
    "Noodles": "noodles noodle ramen broth",
    "Burgers": "burger burgers fries cheeseburger",
    "Brunch": "brunch breakfast pancakes eggs",
    "Coffee": "coffee espresso latte mocha",
    "Dessert": "dessert chocolate cake gelato",
    "Barbecue": "bbq brisket ribs pork",
    "Veggie": "vegetarian vegan tofu",
    "Patio": "outdoor patio seating",
    "Cocktails": "cocktails cocktail margaritas",
}
# Constrain the browser export to general descriptors. No free-form review text.
TERMS = """
pizza crust pepperoni sushi rolls tuna sashimi ramen noodles broth pho thai curry tofu
dumplings soup pork wings beer burger fries steak bacon cheese salad fries chicken meat
brunch breakfast pancakes eggs tacos burrito salsa tortilla mexican coffee latte cafe
espresso tea chocolate dessert cake gelato donuts cupcakes cookies pastry bakery sandwich
bread pasta italian seafood shrimp crab oysters steak ribs bbq brisket vegetarian vegan
music cocktails wine drinks bar margaritas margarita cocktail beer patio outdoor seating
spicy sweet garlic sauce rice chips fish salads tapas chinese lunch dinner brunch
buffet breakfast waffles burgers sandwiches pancakes burritos enchiladas japanese
shopping shoes store clothes selection mall groceries bookstore gym yoga movie theatre
concert tickets hotel pool spa salon massage nails hair haircut car repair tires golf
airport parking park dog hiking trail museum art books games bowling sports happy hour
delivery menu happy tasty homemade atmosphere restaurant friendly service price prices
family kids weekend late quiet casual fresh hot local small large town kitchen parking
""".split()


def payload(fitted):
    vec, basis, net, cat = fitted
    # Restricted inputs let the viewer calculate exact lexical cosine scores
    # with a small Gram matrix instead of exporting the review vocabulary.
    choices = vec.transform(TASTES.values())
    dense = encode(basis.transform(cat.items), net.item)
    projection = basis.transform(choices) @ net.user
    lexical = (cat.items @ choices.T).toarray()
    gram = (choices @ choices.T).toarray()
    terms = sorted(set(TERMS) & vec.vocabulary_.keys())
    matrix = cat.items[:, [vec.vocabulary_[w] for w in terms]].toarray()
    labels = [[terms[j] for j in np.argsort(-row, kind="stable")[:4] if row[j] > 0]
              for row in matrix]
    return dict(tastes=list(TASTES), labels=labels, dense=dense.round(9).tolist(),
                projection=projection.round(9).tolist(), lexical=lexical.round(9).tolist(),
                gram=gram.round(9).tolist(), popularity=cat.popularity.tolist())


def reference(fitted, ids):
    """Full-precision ranking for cross-checking the portable encoder."""
    vec, basis, net, cat = fitted
    words = list(TASTES.values())
    q = normalize(np.asarray(vec.transform([words[i] for i in ids]).sum(axis=0)))
    lexical = (cat.items @ q.T).ravel()
    dense = net.scores(basis.transform(q), basis.transform(cat.items)).ravel()
    order = np.argsort(-lexical, kind="stable")
    pool = order[:25]
    reranked = pool[np.argsort(-dense[pool], kind="stable")]
    return {"text": order[:5].tolist(), "learned": np.argsort(-dense, kind="stable")[:5].tolist(),
            "reranked": reranked[:5].tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "yelp.csv")
    parser.add_argument("--out", type=Path, default=ROOT / "taste-test.html")
    parser.add_argument("--reference", type=Path, help="Save expected rankings for all 78 choices.")
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        stats, fitted = experiment(args.csv)
        data = payload(fitted)
        data["results"] = stats["top10"]
        data["users"] = stats["eligible_users"]
        template = (ROOT / "assets" / "layout.html").read_text(encoding="utf-8")
        script = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
        encoded = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
        args.out.write_text(template.replace("__MODEL__", encoded).replace("__APP__", script),
                            encoding="utf-8")
        if args.reference:
            cases = [{"selection": c, **reference(fitted, c)} for n in (1, 2)
                     for c in itertools.combinations(range(len(TASTES)), n)]
            args.reference.write_text(json.dumps(cases), encoding="utf-8")


if __name__ == "__main__":
    main()
