# Adaptive correspondence budgets: ladder/policy selection (validation) and test evaluation

Reference on test = a single full-budget run (N = 4,000), i.e. the standard estimator. Risk = fraction of pairs the full-budget estimator registers but the policy does not (target ≤ 1 %).


## SC²-PCR

Step 1, fitting pairs (1298, out-of-fold controller): operating point of every candidate at the loss share the certificate can accept for 3034 calibration pairs (cheapest first):

| ladder | policy | parameters | fit risk % | fit mean time (ms) |
|---|---|---|---|---|
| x4 | mdp | 0 | 0.46 | 1208 |
| 250-1000-4000 | mdp | 0 | 0.46 | 1208 |
| 500-4000 | giveup | 0.75, 0.2 | 0.69 | 1261 |
| 500-4000 | threshold | 0.75 | 0.46 | 1269 |
| 500-4000 | mdp | 0 | 0.39 | 1298 |
| 250-500-4000 | giveup | 0.85, 0.15 | 0.46 | 1350 |
| 250-500-4000 | threshold | 0.85 | 0.46 | 1350 |
| x4 | giveup | 0.85, 0.2 | 0.69 | 1371 |
| 250-1000-4000 | giveup | 0.85, 0.2 | 0.69 | 1371 |
| x4 | threshold | 0.85 | 0.46 | 1375 |
| 250-1000-4000 | threshold | 0.85 | 0.46 | 1375 |
| x4 | mondrian | λ per group = 0.7/0.92/0.97 | 0.08 | 1423 |
| 250-1000-4000 | mondrian | λ per group = 0.7/0.92/0.97 | 0.08 | 1423 |
| 500-2000-4000 | giveup | 0.8, 0.15 | 0.62 | 1457 |
| 500-2000-4000 | threshold | 0.8 | 0.46 | 1472 |
| 250-1000-2000-4000 | mdp | 0 | 0.54 | 1478 |
| 250-4000 | giveup | 0.8, 0.3 | 0.69 | 1482 |
| 250-4000 | threshold | 0.8 | 0.46 | 1488 |
| 250-2000-4000 | giveup | 0.8, 0.15 | 0.69 | 1496 |
| 250-2000-4000 | threshold | 0.8 | 0.62 | 1497 |
| 500-4000 | mondrian | λ per group = 0.5/0.92/0.5 | 0.23 | 1521 |
| 500-2000-4000 | mdp | 0 | 0.39 | 1560 |
| 250-2000-4000 | mdp | 0 | 0.46 | 1580 |
| 250-1000-2000-4000 | giveup | 0.85, 0.15 | 0.62 | 1588 |
| 250-4000 | mondrian | λ per group = 0.5/0.85/0.95 | 0.15 | 1589 |
| 250-1000-2000-4000 | threshold | 0.85 | 0.54 | 1597 |
| 250-2000-4000 | mondrian | λ per group = 0.8/0.88/0.97 | 0.15 | 1627 |
| 250-500-4000 | mondrian | λ per group = 0.75/0.92/0.99 | 0.00 | 1689 |
| 250-4000 | mdp | 0 | 0.15 | 1690 |
| doubling | threshold | 0.88 | 0.46 | 1692 |
| doubling | giveup | 0.88, 0 | 0.46 | 1692 |
| 500-2000-4000 | mondrian | λ per group = 0.8/0.93/0.5 | 0.15 | 1729 |
| 250-1000-2000-4000 | mondrian | λ per group = 0.8/0.92/0.98 | 0.15 | 1730 |
| doubling | mondrian | λ per group = 0.8/0.94/0.99 | 0.15 | 1932 |
| full | threshold | 1.01 | 0.00 | 2480 |
| full | mondrian | never stop early | 0.00 | 2480 |
| 250-500-4000 | mdp | -1 | 0.00 | 2672 |
| doubling | mdp | -1 | 0.00 | 3922 |

Step 2, calibration pairs: Learn-then-Test of the chosen candidates only:

| certificate | chosen | certified | parameters | cal RR % | cal risk % | cal mean time (ms) |
|---|---|---|---|---|---|---|
| marginal | x4 / mdp | x4 / mdp | -1 | 69.3 | 0.00 | 2992 |
| mondrian | x4 / mondrian | x4 / mondrian | λ per group = 0.9/0.98/0.99 | 69.0 | 0.26 | 2026 |

## TurboReg

Step 1, fitting pairs (1298, out-of-fold controller): operating point of every candidate at the loss share the certificate can accept for 3034 calibration pairs (cheapest first):

| ladder | policy | parameters | fit risk % | fit mean time (ms) |
|---|---|---|---|---|
| x4 | mdp | 0 | 0.54 | 2057 |
| 250-1000-4000 | mdp | 0 | 0.54 | 2057 |
| x4 | giveup | 0.8, 0.02 | 0.62 | 2130 |
| 250-1000-4000 | giveup | 0.8, 0.02 | 0.62 | 2130 |
| x4 | threshold | 0.8 | 0.62 | 2134 |
| 250-1000-4000 | threshold | 0.8 | 0.62 | 2134 |
| 500-4000 | threshold | 0.7 | 0.54 | 2150 |
| 500-4000 | giveup | 0.7, 0 | 0.54 | 2150 |
| 250-500-4000 | giveup | 0.8, 0.05 | 0.62 | 2200 |
| 250-500-4000 | threshold | 0.8 | 0.62 | 2204 |
| 500-4000 | mdp | 0 | 0.15 | 2270 |
| 500-4000 | mondrian | λ per group = 0.5/0.8/0.5 | 0.08 | 2330 |
| 500-2000-4000 | threshold | 0.8 | 0.54 | 2477 |
| 500-2000-4000 | giveup | 0.8, 0 | 0.54 | 2477 |
| 500-2000-4000 | mdp | 0 | 0.39 | 2502 |
| 250-4000 | giveup | 0.75, 0.3 | 0.69 | 2533 |
| 250-2000-4000 | giveup | 0.8, 0.2 | 0.69 | 2536 |
| 250-2000-4000 | threshold | 0.8 | 0.69 | 2543 |
| 250-4000 | threshold | 0.75 | 0.54 | 2544 |
| doubling | giveup | 0.85, 0.02 | 0.69 | 2642 |
| doubling | threshold | 0.85 | 0.69 | 2647 |
| 250-1000-2000-4000 | giveup | 0.85, 0.2 | 0.69 | 2659 |
| 250-500-4000 | mondrian | λ per group = 0.7/0.93/0.98 | 0.08 | 2667 |
| x4 | mondrian | λ per group = 0.75/0.94/0.98 | 0.15 | 2667 |
| 250-1000-4000 | mondrian | λ per group = 0.75/0.94/0.98 | 0.15 | 2667 |
| 250-1000-2000-4000 | threshold | 0.85 | 0.54 | 2684 |
| 500-2000-4000 | mondrian | λ per group = 0.75/0.92/0.5 | 0.08 | 2886 |
| 250-4000 | mdp | 0 | 0.46 | 2915 |
| 250-4000 | mondrian | λ per group = 0.5/0.9/0.96 | 0.08 | 2983 |
| 250-2000-4000 | mondrian | λ per group = 0.8/0.93/0.97 | 0.15 | 2984 |
| 250-1000-2000-4000 | mondrian | λ per group = 0.85/0.95/0.98 | 0.23 | 3264 |
| doubling | mondrian | λ per group = 0.85/0.96/0.99 | 0.08 | 3553 |
| full | threshold | 1.01 | 0.00 | 4595 |
| full | mondrian | never stop early | 0.00 | 4595 |
| 250-500-4000 | mdp | -1 | 0.00 | 4755 |
| 250-2000-4000 | mdp | -1 | 0.00 | 6076 |
| 250-1000-2000-4000 | mdp | -1 | 0.00 | 6614 |
| doubling | mdp | -1 | 0.00 | 6749 |

Step 2, calibration pairs: Learn-then-Test of the chosen candidates only:

| certificate | chosen | certified | parameters | cal RR % | cal risk % | cal mean time (ms) |
|---|---|---|---|---|---|---|
| marginal | x4 / mdp | full / threshold (fallback) | 1.01 | 69.8 | 0.00 | 4320 |
| mondrian | 500-4000 / mondrian | 500-4000 / mondrian | λ per group = 0.5/0.98/0.98 | 69.7 | 0.13 | 3036 |
