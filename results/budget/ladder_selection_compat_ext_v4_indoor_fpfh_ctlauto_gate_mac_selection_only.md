# Adaptive correspondence budgets: ladder/policy selection (validation) and test evaluation

Reference on test = a single full-budget run (N = 4,000), i.e. the standard estimator. Risk = fraction of pairs the full-budget estimator registers but the policy does not (target ≤ 1 %).

Compatibility-ordered budgets: a truncated budget takes the top-N correspondences by second-order compatibility with the 100 most distinctive ones; the reordering time is charged to every configuration that truncates (adaptive and fixed), never to the full run.


## MAC

Step 1, fitting pairs (1298, out-of-fold controller): operating point of every candidate at the loss share the certificate can accept for 3034 calibration pairs (cheapest first):

| ladder | policy | parameters | fit risk % | fit mean time (ms) |
|---|---|---|---|---|
| x4 | giveup | 0.75, 0.1 | 0.69 | 2117 |
| 250-1000-4000 | giveup | 0.75, 0.1 | 0.69 | 2117 |
| x4 | threshold | 0.75 | 0.62 | 2128 |
| 250-1000-4000 | threshold | 0.75 | 0.62 | 2128 |
| 500-4000 | giveup | 0.7, 0.1 | 0.69 | 2181 |
| 500-4000 | threshold | 0.7 | 0.69 | 2187 |
| x4 | mdp | 0 | 0.54 | 2229 |
| 250-1000-4000 | mdp | 0 | 0.54 | 2229 |
| 250-500-4000 | giveup | 0.8, 0.15 | 0.69 | 2264 |
| 250-500-4000 | threshold | 0.8 | 0.31 | 2307 |
| 500-2000-4000 | threshold | 0.75 | 0.62 | 2361 |
| 500-2000-4000 | giveup | 0.75, 0 | 0.62 | 2361 |
| 250-2000-4000 | giveup | 0.75, 0.05 | 0.69 | 2411 |
| 250-500-4000 | mdp | 0 | 0.54 | 2414 |
| 250-2000-4000 | threshold | 0.75 | 0.69 | 2425 |
| 250-4000 | giveup | 0.75, 0.15 | 0.69 | 2467 |
| 250-2000-4000 | mdp | 0 | 0.46 | 2470 |
| 250-4000 | threshold | 0.75 | 0.62 | 2490 |
| doubling | mdp | 0 | 0.62 | 2578 |
| 500-2000-4000 | mdp | 0 | 0.46 | 2579 |
| 250-1000-2000-4000 | giveup | 0.8, 0.05 | 0.69 | 2583 |
| 250-1000-2000-4000 | threshold | 0.8 | 0.69 | 2590 |
| 500-4000 | mdp | 0 | 0.23 | 2623 |
| 250-1000-2000-4000 | mdp | 0 | 0.62 | 2633 |
| x4 | mondrian | λ per group = 0.7/0.95/0.5 | 0.15 | 2650 |
| 250-1000-4000 | mondrian | λ per group = 0.7/0.95/0.5 | 0.15 | 2650 |
| 250-4000 | mdp | 0 | 0.23 | 2751 |
| doubling | giveup | 0.85, 0.1 | 0.46 | 2789 |
| doubling | threshold | 0.85 | 0.39 | 2843 |
| 250-500-4000 | mondrian | λ per group = 0.75/0.97/0.5 | 0.08 | 2922 |
| 250-4000 | mondrian | λ per group = 0.7/0.95/0.5 | 0.00 | 3060 |
| 250-2000-4000 | mondrian | λ per group = 0.75/0.96/0.5 | 0.08 | 3175 |
| 250-1000-2000-4000 | mondrian | λ per group = 0.75/0.96/0.5 | 0.08 | 3183 |
| 500-4000 | mondrian | λ per group = 0.8/0.98/0.5 | 0.15 | 3394 |
| doubling | mondrian | λ per group = 0.85/0.98/0.5 | 0.08 | 3839 |
| 500-2000-4000 | mondrian | λ per group = 0.85/0.99/0.5 | 0.08 | 4490 |
| full | threshold | 1.01 | 0.00 | 7202 |
| full | mondrian | never stop early | 0.00 | 7202 |

Step 2, calibration pairs: Learn-then-Test of the chosen candidates only:

| certificate | chosen | certified | parameters | cal RR % | cal risk % | cal mean time (ms) |
|---|---|---|---|---|---|---|
| marginal | x4 / giveup | x4 / giveup | 0.9, 0.1 | 70.5 | 0.73 | 3247 |
| mondrian | x4 / mondrian | x4 / mondrian | λ per group = 0.88/0.995/0.5 | 70.9 | 0.20 | 4502 |
