# Adaptive correspondence budgets: ladder/policy selection (validation) and test evaluation

Reference on test = a single full-budget run (N = 4,000), i.e. the standard estimator. Risk = fraction of pairs the full-budget estimator registers but the policy does not (target ≤ 1 %).


## MAC

Step 1, fitting pairs (1298, out-of-fold controller): operating point of every candidate at the loss share the certificate can accept for 3034 calibration pairs (cheapest first):

| ladder | policy | parameters | fit risk % | fit mean time (ms) |
|---|---|---|---|---|
| x4 | giveup | 0.85, 0.05 | 0.69 | 2620 |
| 250-1000-4000 | giveup | 0.85, 0.05 | 0.69 | 2620 |
| x4 | threshold | 0.85 | 0.69 | 2625 |
| 250-1000-4000 | threshold | 0.85 | 0.69 | 2625 |
| 500-4000 | giveup | 0.7, 0.2 | 0.62 | 2644 |
| 500-4000 | threshold | 0.7 | 0.54 | 2662 |
| 500-2000-4000 | threshold | 0.8 | 0.69 | 2764 |
| 500-2000-4000 | giveup | 0.8, 0 | 0.69 | 2764 |
| 250-500-4000 | giveup | 0.88, 0.2 | 0.62 | 2939 |
| 500-2000-4000 | mdp | 0 | 0.46 | 2954 |
| 250-500-4000 | threshold | 0.88 | 0.46 | 2957 |
| 250-500-4000 | mondrian | λ per group = 0.7/0.93/0.5 | 0.23 | 3033 |
| 250-2000-4000 | giveup | 0.85, 0.2 | 0.69 | 3126 |
| 250-1000-2000-4000 | giveup | 0.88, 0.05 | 0.69 | 3130 |
| 250-1000-2000-4000 | threshold | 0.88 | 0.69 | 3137 |
| x4 | mondrian | λ per group = 0.96/0.93/0.5 | 0.23 | 3138 |
| 250-1000-4000 | mondrian | λ per group = 0.96/0.93/0.5 | 0.23 | 3138 |
| doubling | giveup | 0.88, 0.05 | 0.69 | 3146 |
| 250-2000-4000 | threshold | 0.85 | 0.62 | 3153 |
| doubling | threshold | 0.88 | 0.69 | 3153 |
| 500-4000 | mdp | 0 | 0.39 | 3180 |
| 250-4000 | giveup | 0.8, 0.2 | 0.62 | 3425 |
| 250-4000 | threshold | 0.8 | 0.54 | 3439 |
| 500-4000 | mondrian | λ per group = 0.5/0.96/0.5 | 0.00 | 3497 |
| doubling | mondrian | λ per group = 0.9/0.95/0.5 | 0.23 | 3582 |
| 500-2000-4000 | mondrian | λ per group = 0.85/0.95/0.5 | 0.15 | 3583 |
| 250-2000-4000 | mondrian | λ per group = 0.9/0.93/0.5 | 0.15 | 3607 |
| 250-4000 | mondrian | λ per group = 0.5/0.9/0.5 | 0.15 | 3698 |
| 250-1000-2000-4000 | mondrian | λ per group = 0.96/0.95/0.5 | 0.23 | 3819 |
| 250-4000 | mdp | 0 | 0.08 | 4177 |
| full | threshold | 1.01 | 0.00 | 7202 |
| full | mondrian | never stop early | 0.00 | 7202 |
| 250-500-4000 | mdp | -1 | 0.00 | 7339 |
| x4 | mdp | -1 | 0.00 | 7622 |
| 250-1000-4000 | mdp | -1 | 0.00 | 7622 |
| 250-2000-4000 | mdp | -1 | 0.00 | 8958 |
| 250-1000-2000-4000 | mdp | -1 | 0.00 | 9322 |
| doubling | mdp | -1 | 0.00 | 9404 |

Step 2, calibration pairs: Learn-then-Test of the chosen candidates only:

| certificate | chosen | certified | parameters | cal RR % | cal risk % | cal mean time (ms) |
|---|---|---|---|---|---|---|
| marginal | x4 / giveup | x4 / giveup | 0.93, 0.05 | 70.4 | 0.73 | 3467 |
| mondrian | 250-500-4000 / mondrian | 250-500-4000 / mondrian | λ per group = 0.96/0.99/0.98 | 70.8 | 0.30 | 4198 |
