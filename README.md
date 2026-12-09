# PackLab

PackLab turns a small order manifest into carton assignments under a weight and volume budget. Compare the packing you get in input order with a largest-first heuristic and inspect the best assignment the solver found.

## Run the demo

Run from this repository with Python 3.11 or later. It uses the standard library.

```console
python -m packlab serve
python -m packlab plan --example kits
python -m packlab plan --csv order.csv --grams 10000 --ml 10000
python -m unittest discover -s tests -v
```

Open [PackLab](http://127.0.0.1:8155/). The workshop order puts two small items first. Input-order first fit needs **three** cartons. Packing larger items first needs **two**. Total weight and volume require at least two, so this result is provably minimal. Select a result to see which items and how much weight and volume went into each carton.

Edit the example or use a CSV with one unique name per item and whole units.

```csv
item,grams,ml
Adapters,4000,3500
Toolkits,6000,6200
```

## Algorithm and scope

- First fit assigns each item to the earliest carton with sufficient remaining weight and volume. The largest-first variant sorts by the larger fraction of either capacity an item uses. The follow-up search starts with the better of both.
- For up to 12 items, branch-and-bound asks whether a better assignment exists. It prunes on remaining capacity and merges states where the remaining capacities are the same up to carton order. It reports whether it proved optimality and how many search states it checked. Above 12 items, the program checks whether the best heuristic meets the capacity lower bound. It marks other results as feasible with minimality unverified.
- The lower bound is the larger of the total-weight and total-volume bounds. Cartons are identical. The model checks summed volume and weight. It does not model 3D geometry, stacking, padding, orientation, or carrier restrictions.

A useful experiment is to measure the heuristic gap on small manifests with an optimal result. Vary the association between weight and volume to see which orderings fail. [First Fit analysis](https://doi.org/10.4230/LIPIcs.STACS.2013.538)

[Engineering walkthrough](ENGINEERING.md) covers a reproducible comparison, the expected evidence, and the model boundary.
