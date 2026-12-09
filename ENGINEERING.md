# Engineering walkthrough

## Reproduce the comparison

Use the [README setup](README.md) to start the bundled demo and run the checks.

Pack a fixed manifest with the baseline and bounded solver. Open the assignment view and check a carton near its allowed weight.

## Verify the result

Every item appears in a valid carton, and weight and volume constraints hold. Lower carton count can still have a worse secondary cost under a different carton mix.

## Explain the tradeoff

Aggregate volume is a necessary condition and leaves out 3D fit, fragile items, rotation restrictions, labor, and shipping surcharges.
