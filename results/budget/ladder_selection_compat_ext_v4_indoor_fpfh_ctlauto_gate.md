# Adaptive correspondence budgets: ladder/policy selection (validation) and test evaluation

Reference on test = a single full-budget run (N = 4,000), i.e. the standard estimator. Risk = fraction of pairs the full-budget estimator registers but the policy does not (target ≤ 1 %).

Compatibility-ordered budgets: a truncated budget takes the top-N correspondences by second-order compatibility with the 100 most distinctive ones; the reordering time is charged to every configuration that truncates (adaptive and fixed), never to the full run.


## SC²-PCR

Step 1, fitting pairs (1298, out-of-fold controller): operating point of every candidate at the loss share the certificate can accept for 3034 calibration pairs (cheapest first):

| ladder | policy | parameters | fit risk % | fit mean time (ms) |
|---|---|---|---|---|
| 500-4000 | giveup | 0.6, 0.1 | 0.62 | 1053 |
| 500-4000 | threshold | 0.6 | 0.62 | 1055 |
| 250-500-4000 | giveup | 0.8, 0.15 | 0.62 | 1150 |
| 250-500-4000 | threshold | 0.8 | 0.46 | 1164 |
| 250-500-4000 | mdp | 0 | 0.31 | 1169 |
| 250-4000 | giveup | 0.75, 0.15 | 0.69 | 1178 |
| 250-4000 | threshold | 0.75 | 0.69 | 1182 |
| x4 | giveup | 0.8, 0.1 | 0.54 | 1184 |
| 250-1000-4000 | giveup | 0.8, 0.1 | 0.54 | 1184 |
| x4 | threshold | 0.8 | 0.54 | 1187 |
| 250-1000-4000 | threshold | 0.8 | 0.54 | 1187 |
| x4 | mdp | 0 | 0.54 | 1223 |
| 250-1000-4000 | mdp | 0 | 0.54 | 1223 |
| 500-2000-4000 | threshold | 0.7 | 0.69 | 1243 |
| 500-2000-4000 | giveup | 0.7, 0 | 0.69 | 1243 |
| 500-4000 | mdp | 0 | 0.23 | 1245 |
| x4 | mondrian | λ per group = 0.5/0.9/0.5 | 0.15 | 1246 |
| 250-1000-4000 | mondrian | λ per group = 0.5/0.9/0.5 | 0.15 | 1246 |
| 250-4000 | mondrian | λ per group = 0.5/0.85/0.5 | 0.08 | 1284 |
| 500-4000 | mondrian | λ per group = 0.5/0.88/0.5 | 0.08 | 1309 |
| 250-500-4000 | mondrian | λ per group = 0.5/0.92/0.5 | 0.00 | 1321 |
| 250-2000-4000 | giveup | 0.8, 0.15 | 0.46 | 1339 |
| 250-1000-2000-4000 | mdp | 0 | 0.62 | 1350 |
| 250-2000-4000 | threshold | 0.8 | 0.46 | 1367 |
| 250-4000 | mdp | 0 | 0.15 | 1394 |
| 250-1000-2000-4000 | giveup | 0.8, 0.1 | 0.69 | 1400 |
| 250-1000-2000-4000 | threshold | 0.8 | 0.69 | 1409 |
| doubling | giveup | 0.8, 0.1 | 0.69 | 1428 |
| doubling | threshold | 0.8 | 0.69 | 1441 |
| 250-2000-4000 | mondrian | λ per group = 0.7/0.88/0.5 | 0.15 | 1454 |
| 500-2000-4000 | mdp | 0 | 0.46 | 1474 |
| 250-1000-2000-4000 | mondrian | λ per group = 0.7/0.9/0.5 | 0.15 | 1553 |
| 500-2000-4000 | mondrian | λ per group = 0.7/0.9/0.5 | 0.15 | 1557 |
| 250-2000-4000 | mdp | 0 | 0.15 | 1560 |
| doubling | mondrian | λ per group = 0.7/0.92/0.5 | 0.15 | 1642 |
| full | threshold | 1.01 | 0.00 | 2556 |
| full | mondrian | never stop early | 0.00 | 2556 |
| doubling | mdp | -1 | 0.00 | 3865 |

Step 2, calibration pairs: Learn-then-Test of the chosen candidates only:

| certificate | chosen | certified | parameters | cal RR % | cal risk % | cal mean time (ms) |
|---|---|---|---|---|---|---|
| marginal | 500-4000 / giveup | 500-4000 / giveup | 0.6, 0.1 | 68.8 | 0.73 | 1297 |
| mondrian | x4 / mondrian | x4 / mondrian | λ per group = 0.5/0.995/0.5 | 69.1 | 0.23 | 1924 |

### SC²-PCR, v4_blind_hi test (1290 pairs)

| configuration | RR % | mean time (ms) | ΔRR vs full, pp [95% UB] | non-inferior | speed-up vs full [95% CI] | McNemar p | risk % |
|---|---|---|---|---|---|---|---|
| marginal: 500-4000 / giveup | 82.71 | 763 | +2.09 [+2.87] | False | 3.45× [3.19, 3.75] | 7.43e-06 | 2.48 |
| mondrian: x4 / mondrian | 84.65 | 1485 | +0.16 [+0.31] | True | 1.78× [1.69, 1.87] | 0.5 | 0.16 |
| fixed budget N=250 (single run) | 70.78 | 68 | | | | | |
| fixed budget N=500 (single run) | 73.80 | 133 | | | | | |
| fixed budget N=1000 (single run) | 77.83 | 322 | | | | | |
| fixed budget N=2000 (single run) | 81.78 | 892 | | | | | |
| fixed budget N=4000 (single run) | 84.81 | 2635 | | | | | |

### SC²-PCR, v4_blind_lo test (617 pairs)

| configuration | RR % | mean time (ms) | ΔRR vs full, pp [95% UB] | non-inferior | speed-up vs full [95% CI] | McNemar p | risk % |
|---|---|---|---|---|---|---|---|
| marginal: 500-4000 / giveup | 43.11 | 1896 | +0.81 [+1.46] | True | 1.35× [1.29, 1.42] | 0.125 | 0.97 |
| mondrian: x4 / mondrian | 43.92 | 2493 | +0.00 [+0.00] | True | 1.03× [1.01, 1.04] | 1 | 0.00 |
| fixed budget N=250 (single run) | 24.31 | 71 | | | | | |
| fixed budget N=500 (single run) | 27.07 | 144 | | | | | |
| fixed budget N=1000 (single run) | 31.77 | 338 | | | | | |
| fixed budget N=2000 (single run) | 36.95 | 922 | | | | | |
| fixed budget N=4000 (single run) | 43.92 | 2560 | | | | | |

## TurboReg

Step 1, fitting pairs (1298, out-of-fold controller): operating point of every candidate at the loss share the certificate can accept for 3034 calibration pairs (cheapest first):

| ladder | policy | parameters | fit risk % | fit mean time (ms) |
|---|---|---|---|---|
| 500-4000 | giveup | 0.6, 0.1 | 0.69 | 1782 |
| 500-4000 | threshold | 0.6 | 0.62 | 1786 |
| 250-500-4000 | threshold | 0.75 | 0.69 | 1945 |
| 250-500-4000 | giveup | 0.75, 0 | 0.69 | 1945 |
| 250-4000 | threshold | 0.75 | 0.69 | 1970 |
| 250-4000 | giveup | 0.75, 0 | 0.69 | 1970 |
| x4 | mdp | 0 | 0.23 | 1998 |
| 250-1000-4000 | mdp | 0 | 0.23 | 1998 |
| x4 | threshold | 0.8 | 0.69 | 2025 |
| x4 | giveup | 0.8, 0 | 0.69 | 2025 |
| 250-1000-4000 | threshold | 0.8 | 0.69 | 2025 |
| 250-1000-4000 | giveup | 0.8, 0 | 0.69 | 2025 |
| 500-2000-4000 | giveup | 0.7, 0.1 | 0.69 | 2056 |
| 250-4000 | mdp | 0 | 0.39 | 2076 |
| 250-500-4000 | mdp | 0 | 0.46 | 2078 |
| 500-2000-4000 | threshold | 0.7 | 0.54 | 2087 |
| 250-4000 | mondrian | λ per group = 0.5/0.88/0.5 | 0.15 | 2208 |
| 250-2000-4000 | threshold | 0.8 | 0.69 | 2256 |
| 250-2000-4000 | giveup | 0.8, 0 | 0.69 | 2256 |
| 250-500-4000 | mondrian | λ per group = 0.6/0.92/0.5 | 0.15 | 2268 |
| x4 | mondrian | λ per group = 0.7/0.92/0.5 | 0.08 | 2332 |
| 250-1000-4000 | mondrian | λ per group = 0.7/0.92/0.5 | 0.08 | 2332 |
| 500-4000 | mondrian | λ per group = 0.6/0.92/0.5 | 0.08 | 2346 |
| 250-1000-2000-4000 | mdp | 0 | 0.31 | 2414 |
| 500-4000 | mdp | 0 | 0.23 | 2437 |
| 250-2000-4000 | mdp | 0 | 0.15 | 2461 |
| 250-1000-2000-4000 | giveup | 0.85, 0.1 | 0.54 | 2524 |
| 250-1000-2000-4000 | threshold | 0.85 | 0.39 | 2539 |
| doubling | mdp | 0 | 0.39 | 2548 |
| 250-2000-4000 | mondrian | λ per group = 0.7/0.92/0.5 | 0.15 | 2561 |
| 500-2000-4000 | mdp | 0 | 0.15 | 2568 |
| doubling | giveup | 0.85, 0.1 | 0.69 | 2590 |
| doubling | threshold | 0.85 | 0.54 | 2609 |
| 250-1000-2000-4000 | mondrian | λ per group = 0.7/0.92/0.5 | 0.15 | 2680 |
| 500-2000-4000 | mondrian | λ per group = 0.7/0.93/0.5 | 0.08 | 2751 |
| doubling | mondrian | λ per group = 0.75/0.93/0.5 | 0.15 | 2909 |
| full | threshold | 1.01 | 0.00 | 4329 |
| full | mondrian | never stop early | 0.00 | 4329 |

Step 2, calibration pairs: Learn-then-Test of the chosen candidates only:

| certificate | chosen | certified | parameters | cal RR % | cal risk % | cal mean time (ms) |
|---|---|---|---|---|---|---|
| marginal | 500-4000 / giveup | 500-4000 / giveup | 0.7, 0.1 | 69.2 | 0.66 | 2269 |
| mondrian | 250-4000 / mondrian | 250-4000 / mondrian | λ per group = 0.5/0.99/0.5 | 69.7 | 0.13 | 3032 |

### TurboReg, v4_blind_hi test (1290 pairs)

| configuration | RR % | mean time (ms) | ΔRR vs full, pp [95% UB] | non-inferior | speed-up vs full [95% CI] | McNemar p | risk % |
|---|---|---|---|---|---|---|---|
| marginal: 500-4000 / giveup | 82.87 | 1374 | +1.71 [+2.40] | False | 3.20× [2.97, 3.45] | 0.000113 | 2.09 |
| mondrian: 250-4000 / mondrian | 84.42 | 2406 | +0.16 [+0.31] | True | 1.83× [1.74, 1.92] | 0.5 | 0.16 |
| fixed budget N=250 (single run) | 70.47 | 190 | | | | | |
| fixed budget N=500 (single run) | 73.57 | 319 | | | | | |
| fixed budget N=1000 (single run) | 78.06 | 658 | | | | | |
| fixed budget N=2000 (single run) | 81.94 | 1573 | | | | | |
| fixed budget N=4000 (single run) | 84.57 | 4398 | | | | | |

### TurboReg, v4_blind_lo test (617 pairs)

| configuration | RR % | mean time (ms) | ΔRR vs full, pp [95% UB] | non-inferior | speed-up vs full [95% CI] | McNemar p | risk % |
|---|---|---|---|---|---|---|---|
| marginal: 500-4000 / giveup | 44.41 | 3240 | +0.81 [+1.46] | True | 1.31× [1.25, 1.38] | 0.125 | 0.97 |
| mondrian: 250-4000 / mondrian | 45.22 | 4081 | +0.00 [+0.00] | True | 1.04× [1.02, 1.06] | 1 | 0.00 |
| fixed budget N=250 (single run) | 24.80 | 163 | | | | | |
| fixed budget N=500 (single run) | 27.55 | 314 | | | | | |
| fixed budget N=1000 (single run) | 30.96 | 647 | | | | | |
| fixed budget N=2000 (single run) | 37.60 | 1553 | | | | | |
| fixed budget N=4000 (single run) | 45.22 | 4245 | | | | | |
