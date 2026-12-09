# Evaluation protocol v2 (pre-registered)

Frozen on 2026-10-19, before any of the new data below was downloaded, generated or looked at. Every rule here is
fixed; deviations, if any, are listed at the end with their reason. The paper's blind claims rest only on the blind
test sets, each evaluated exactly once under this protocol.

## Why a second protocol

The first protocol had three problems that no re-analysis can fix:
1. the 3DMatch validation scenes served both the design of the method and its certification;
2. the 3DMatch/3DLoMatch and KITTI odometry test sets were evaluated under several versions of the method;
3. FCGF features exist only for the test sets, so FCGF fitting and calibration used held-out test pairs.

Protocol v2 adds fresh data for calibration and testing, computes FCGF features for every split, and keeps the
previously seen test sets only as development benchmarks for comparability.

## Method (unchanged, frozen)

CAB exactly as implemented in `scripts/select_ladder.py` at this commit: two-pass compatibility ordering
(P = 500, m = 100), budgets {250, 500, 1000, 2000, 4000}, the 15 candidate ladders and the full budget, the
controller features and the three policy families, risk level eps = 1 %, delta = 0.1, G = 3 difficulty groups
(terciles of the first-stage observable on the fitting pairs), choose-then-certify (5-fold out-of-fold controller
scores on the fitting pairs, loss tolerance matched to the calibration set's size), the dominance rule (a certified
policy that never stops early runs the full budget). Both orderings (ratio, compatibility) and the marginal
certificate are evaluated, as before.

Pre-registered variant, reported in the supplementary: a worst-case bound rho in {0.10, 0.25}. A ladder is a
candidate only if running all its stages costs at most (1 + rho) times the full budget on 95 % of the fitting pairs.

## Data

### Indoor, FPFH (3DMatch training scenes; FPFH is not learned, so any scene is fair)
- The 75 training scenes are permuted with `numpy.random.default_rng(20261019)`. Scenes are assigned in this order to
  the blind test until it holds at least 3,500 pairs with overlap > 0.1, then to calibration until it holds at least
  3,500 such pairs; the remaining scenes are the fitting scenes.
- Pairs with overlap <= 0.1 are excluded everywhere. Blind test: a random subsample of 3,000 pairs (seed 1); it is
  reported in two parts, overlap > 0.3 (3DMatch-like) and 0.1-0.3 (3DLoMatch-like). Calibration: a random subsample
  of 3,000 pairs (seed 2). Fitting: the existing 1,000-pair training sample restricted to fitting scenes, topped up to
  1,000 with a random sample (seed 3) of the other fitting-scene pairs.
- Development benchmarks: the official 3DMatch (1,623) and 3DLoMatch (1,781) test pairs, with the same calibration.
- The validation scenes (design data) are not used.

### Indoor, FCGF (official 3DMatch 5 cm weights; FCGF was trained on all 3DMatch training scenes)
- Features computed with `acpr.fcgf_net` (verified identical to the released features, `scripts/verify_fcgf.py`).
- Fitting: the indoor FPFH fitting pairs. Calibration: the 1,331 validation-scene pairs (not seen by FCGF's training;
  their FCGF outcomes were never looked at). Development benchmarks: official 3DMatch and 3DLoMatch test pairs.
- No blind indoor FCGF test exists: FCGF has seen every training scene, and the test scenes were seen by us.

### Outdoor, FPFH and FCGF (KITTI)
- Fitting: the existing 300 KITTI odometry training pairs (sequences 0-5).
- New data: the KITTI raw drives that are not part of odometry sequences 0-10 (neither FCGF nor this project has
  used them). Scans are fetched by HTTP range requests from the official archives. Pairs follow FCGF's rule (start
  at the first frame, partner = the frame before the first one more than 10 m away, next start = partner + 1), with
  poses from the drive's OXTS (GPS/IMU) data refined by point-to-point ICP exactly as in FCGF (0.05 m voxels, 0.2 m
  correspondence distance, 200 iterations). A pair is dropped if ICP moves the GPS/IMU pose by more than 1 m or 5
  degrees (failed refinement); the number dropped is reported.
- The eligible drives are permuted with `numpy.random.default_rng(20261019)`; drives are assigned to the blind test
  until it holds at least 800 pairs, then to calibration until it holds at least 1,600 pairs.
- Development benchmark: the 555 KITTI odometry test pairs (sequences 8-10).
- FPFH: 0.3 m voxel grid as before. FCGF: official KITTI v0.3 32-dim weights on raw scans quantised at 0.3 m.

## Evaluation
- Success: RE <= 15 deg and TE <= 30 cm indoors, RE <= 5 deg and TE <= 60 cm outdoors.
- Each blind test set is evaluated once, for every configuration listed above, after all selections are written to
  disk; nothing is changed afterwards. Live timing: 300 random test pairs per set, as before.
- Cost: live wall-clock time and the analytic operation count.

## Deviations

1. **Outdoor split (2026-10-19, before any scan of these drives was downloaded or processed).** The 145 KITTI raw
   drives outside odometry sequences 0-10 yield 1,332 pairs under FCGF's rule (49 drives move far enough), not the
   2,400 the split above assumed. Denser pairings would create near-duplicate pairs, which a binomial certificate
   must not see. Amended split:
   - FPFH: calibration on the odometry validation pairs (180) and the held-out odometry training pairs (1,058),
     which were never used for design (FPFH is not learned, so FCGF's training does not matter); blind test: all
     1,332 raw-drive pairs.
   - FCGF: the raw drives, permuted with `numpy.random.default_rng(20261019)`, go to FCGF calibration until it holds
     at least 1,100 pairs (FCGF needs calibration data it was not trained on); the remaining drives form the FCGF
     blind test. The odometry test pairs remain the development benchmark.

# Evaluation protocol v3 (pre-registered 2026-10-21)

Frozen before any v3 split was generated and before any v3 test pair was processed. Reason: after the v2 blind
evaluation, exploration on development data only (`results/explore/SUMMARY.md`) found two improvements. Because they
were found after the v2 blind sets had been seen, their claim needs a fresh blind test.

## Method v3 (frozen, `scripts/select_ladder.py --controller auto --gate`)
CAB exactly as in v2, plus two choices made without test data:
1. **Controller classifier.** For each dataset, estimator and ordering, the stopping controller (p_now, p_fin) uses
   one of: logistic regression C=1 (v2), logistic regression C=0.1, quadratic logistic regression (degree-2
   features, C=0.1), gradient-boosted trees (`acpr.analysis.fit_classifier` kinds `logit`, `logit_c01`, `poly2`,
   `hgb`). The kind is the one whose chosen candidate (step 1 of choose-then-certify, out-of-fold) has the lowest
   mean cost on the fitting pairs. Only the chosen candidate is certified, as in v2.
2. **Hardness gate** (`acpr.gate`). Pre-estimation signals of the correspondences predict whether CAB would cost
   more than the full budget; predicted-hard pairs run the full budget directly. Classifier (logistic or boosted
   trees) and threshold minimise the 5-fold out-of-fold total cost on the fitting and calibration pairs. The gate
   can only remove losses, so the certificate is unchanged.
Everything else (ladders, families, eps, delta, G, dominance rule, both orderings, marginal certificate) as in v2.

## Data v3 (indoor, FPFH)
- The 53 v2 fitting scenes are permuted with `numpy.random.default_rng(20261021)` and assigned to the v3 blind test
  until it holds at least 3,500 pairs with overlap > 0.1. Blind test: a random sample of 3,000 of them (seed 1),
  reported above and below 30 % overlap.
- v3 fitting pairs: the v2 fitting pairs outside the v3 blind scenes, topped up to 1,000 with random pairs (seed 3)
  of the remaining fitting scenes. Calibration: the v2 calibration pairs, unchanged.
- No pair of the v3 blind scenes has ever been evaluated as a test pair; pairs of these scenes that served as v2
  fitting pairs (and in the exploration as fitting data) are removed from fitting.
- Outdoor and FCGF: no fresh data exist. Method v3 is also evaluated on every v2 test set; those results are
  reported as non-blind for v3.

## Evaluation v3
- The v3 blind test is evaluated once, for method v2 and method v3 (both re-fitted on the v3 fitting pairs), after
  all selections are written to disk. Live timing: 300 random v3 blind pairs, every configuration on the same pairs.
- The paper reports method v3 as the main method only if it is non-inferior to the full budget and within the risk
  level on the v3 blind test; otherwise v2 remains the main method and v3 is reported as a negative result.

## Deviations v3

1. **No leakage (2026-10-21, after the v3 split was generated and before any v3 test pair was logged or processed).**
   A leakage check found that 377 of the 3,000 sampled v3 blind pairs had appeared in earlier logs as fitting or
   training pairs (never as test pairs): 237 v2 fitting pairs (also fitting data of the exploration), and pairs of
   the first protocol's training sample and of the pose-search training logs. They are removed from the blind test,
   which therefore holds only pairs that nothing has ever processed: 2,623 pairs (1,976 above and 647 below 30 %
   overlap; `scripts/make_splits_v3.py`, `results/protocol_v3/indoor_splits.json`). The blind scenes are disjoint
   from every set that fits, calibrates, chooses or gates method v3; other pairs of these scenes were v2 fitting
   pairs, which method v3 does not use. No 3DMatch training scene is free of earlier logs, so scene-level freshness
   with respect to protocol v2 is not attainable within 3DMatch; this is stated in the paper.

# Evaluation protocol v4 (pre-registered 2026-10-22, before the v4 split was generated)

Reason: after protocol v3, analyses on fitting, calibration and development data only found that (a) the speed-up is
limited by the calibration set's size (with ~1,000 calibration pairs per difficulty group no loss can be accepted, and
the 3DMatch speed-up still rose from 1.37x to 1.55x between 2,400 and 3,000 calibration pairs), (b) the choice among
controller configurations is limited by the fitting set's size (with 1,000 fitting pairs the best configurations
differ by about one standard error), and (c) part of the gate's live cost is the per-call overhead of scikit-learn
predictions. v4 enlarges both sets, widens the choice and evaluates the fitted models natively.

## Method v4 (frozen candidate space and choice rule)
- Candidates, for each estimator, with the compatibility order: controller signals {base (v3), base + geometric
  verification of each stage's pose (`scripts/explore/verify_features.py`), base + correspondence-geometry
  uncertainty (`scripts/explore/geom_features.py`), base + both} x classifier {logit, poly2, hgb} x number of
  difficulty groups G in {2, 3} x gate {off, on}. Ladders, families, eps = 1 %, delta = 0.1, the dominance rule and
  choose-then-certify as in v3; the extra signals' measured cost is charged to every visited stage.
- Choice: the configuration with the lowest out-of-fold mean cost on the v4 fitting pairs (gate on: times one minus
  the gate's out-of-fold saving, the gate trained on fitting + calibration pairs as in v3). Configurations within one
  standard error of the best are tied; among ties the simplest wins: fewest extra signals, then logit < poly2 < hgb,
  then G = 3 (the v3 default) before G = 2, then no gate. The ratio order is reported for the chosen configuration.
- Implementation: the fitted classifiers and the gate are evaluated natively (NumPy); their decisions must equal
  scikit-learn's on every fitting and calibration pair before any blind pair is processed.

## Data v4 (indoor, FPFH)
- Pool: the 56 3DMatch training scenes that were not a blind scene of protocol v2 or v3 (13 v2 calibration scenes,
  43 v2 fitting scenes); pairs with overlap > 0.1.
- Blind test: pool scenes permuted with `numpy.random.default_rng(20261022)` and assigned until they hold at least
  3,500 eligible pairs; a random sample of 3,000 of their pairs (seed 1), minus every pair that appears in any earlier
  log under any role; reported above and below 30 % overlap.
- Calibration: the eligible pairs of the other pool scenes that appear in no earlier log, at most 6,000 (random,
  seed 2).
- Fitting: the eligible pairs of the other pool scenes that already have compatibility- and ratio-order budget logs
  (earlier fitting and calibration pairs); no new fitting logs.
- The blind scenes are disjoint from the fitting and calibration pairs; blind and calibration pairs were never
  processed before. No fresh outdoor or FCGF data exist: v4 is indoor FPFH only, and is also reported on the earlier
  test sets as not blind.

## Evaluation v4
- Order: calibration logs and signals; every selection (methods v2, v3 and v4, all fitted and certified on the v4
  fitting and calibration pairs) written to disk; only then are the blind pairs logged and evaluated, once.
- Live timing: 300 random blind pairs per overlap part, the full budget and the v2, v3 and v4 configurations on the
  same pairs, rotating order, on an otherwise idle machine.
- Adoption rule: v4 replaces v3 as the paper's method only if, on the v4 blind test, it is non-inferior and within the
  risk level for both estimators at both overlap levels, and its live mean time is lower than v3's on the same pairs
  above 30 % overlap for both estimators (paired scene-stratified bootstrap ratio of mean times above 1), with the 95 %
  interval above 1 for at least one of them. Otherwise v3 stays and v4 is reported as a negative or partial result.

## Status of protocol v4 (2026-10-22, 14:20)
**Not executed.** The v4 split was generated (`scripts/make_splits_v4.py`: metadata only; the fitting pairs' existing
logs were copied), but no v4 calibration or blind pair was logged, processed or looked at. The authors decided to
strengthen the evaluation of the final method (v3) instead: component ablations on earlier test sets, per-scene and
group-wise checks of the fresh blind result, and a third estimator (pre-registered separately before it is run).

# Protocol v3, addendum A: a third estimator, MAC (pre-registered 2026-10-22, before any MAC run on a blind pair)

Purpose: test whether the final method (v3), frozen, carries over to another graph-based estimator.
- Estimator: MAC (Zhang et al., 2023), re-implemented on CPU after the authors' implementation (`src/acpr/mac.py`):
  first-order compatibility max(0, 1 - d^2/tau^2) pruned below 0.99, second-order graph, maximal cliques of at least
  three nodes (igraph), node-guided clique selection, instance-equal SVD hypotheses, MAE scoring, 20-iteration
  refinement (always applied; the authors' demo keeps it only if it is closer to the ground truth, which uses the
  ground truth); tau = 0.10 m. Same FPFH correspondences, budgets, orderings and success criterion as the other
  estimators. Fidelity is reported against the published FPFH recall (3DMatch 84.10 %, 3DLoMatch 40.88 %).
- Methods: the final method (classifier chosen on the fitting pairs among the four v3 kinds, hardness gate) and CAB
  without the gate (logistic controller), unchanged, with the v3 choice and certification rules.
- Data (indoor FPFH only; no outdoor or FCGF runs): the v3 split (fitting v3_fit, calibration v2_cal, fresh blind test
  v3_blind_hi / v3_blind_lo, evaluated once for MAC), and the protocol-v2 indoor family (fitting v2_fit, calibration
  v2_cal; held-out scenes and 3DMatch / 3DLoMatch, reported as earlier test sets).
- Order: MAC logs of the fitting and calibration pairs and every MAC selection are written to disk before MAC runs on
  any blind pair; then the blind pairs are logged and evaluated once, and timed live (300 pairs per overlap part,
  full budget and both configurations on the same pairs). All results are reported, favourable or not.

# Protocol v3, addendum B: MAC on every family, with the authors' graph reduction (pre-registered 2026-10-22, 22:30, before any MAC run on a test pair)

Amends addendum A before MAC ran on any test pair: only 520 fitting pairs (v3_fit) had been logged, with addendum A's
implementation; those logs are archived (logs/mac_python_impl/) and not used.
- Scope: MAC is evaluated on every family of test sets of SC2-PCR and TurboReg, with the same fitting, calibration and
  test splits and the same methods as in addendum A (CAB without the gate with the logistic controller; the final
  method, with the classifier kind chosen on the fitting pairs and the hardness gate), both orderings, the v3 choice and
  certification rules: indoor FPFH (addendum A: families v3_indoor_fpfh and v2_indoor_fpfh), KITTI with FPFH
  (v2_kitti_fpfh: fitting kitti_train, calibration kitti_val + kitti_calib, tests kitti_raw_blind and kitti_test),
  indoor FCGF (v2_indoor_fcgf: fcgfown_v2_fit, fcgfown_val; tests fcgfown_3DMatch, fcgfown_3DLoMatch) and KITTI with
  FCGF (v2_kitti_fcgf: fcgfown_kitti_fit, fcgfown_kitti_raw_cal; tests fcgfown_kitti_raw_blind, fcgfown_kitti_test).
- Implementation (`src/acpr/mac.py`): addendum A's MAC plus two parts of the authors' C++ implementation, which
  produced their published results. (1) Graph reduction before the clique search, on every graph: weighted clustering
  coefficient of every node on the second-order graph, threshold min(Otsu, mean, total coefficient); if it exceeds 3
  and there are more than 50 correspondences, only the edges among the most clustered nodes (at least about 50) are
  kept. (2) The C++ KITTI setting outdoors: tau = 0.6 m, edge cut-off 0.9 with FPFH and 0.999 with FCGF, cliques of at
  least 4 nodes. Indoors, for both descriptors, the compatibility graph stays that of the Python implementation
  (tau = 0.10 m, cut-off 0.99, cliques of at least 3; the C++ indoor graph depends on the resolution of the authors'
  point-cloud files). Success is judged after the refinement, as for the other estimators.
  Reason: without the reduction, the clique search on dense graphs (pairs with many inliers: easy indoor pairs, most
  FCGF pairs) explodes (16.5 million maximal cliques and ~6 min per run on an indoor FPFH fitting pair; with the
  reduction 2,768 cliques, 2 s, still registered), so addendum A's MAC was far slower than the authors' published MAC
  on exactly the easy pairs, which would inflate the savings of any adaptive wrapper, and the FCGF families could not be
  run. Checks (fitting pairs and synthetic graphs only): the reduction reproduces a literal transcription of the C++
  loops on random and planted-cluster graphs; graphs it does not reduce give results identical to addendum A's
  implementation (3 fitting pairs); full-budget runs on 6 fitting pairs of each family take 1-35 s and agree with
  SC2-PCR's success on every one.
- Fidelity is reported against MAC's published recall (FPFH: 3DMatch 84.10 %, 3DLoMatch 40.88 %, KITTI 99.46 %;
  FCGF: 3DMatch 93.72 %, 3DLoMatch 59.85 %, KITTI 97.84 %).
- Order, family by family (indoor FPFH, KITTI FPFH, indoor FCGF, KITTI FCGF): MAC logs of the fitting and calibration
  pairs and every MAC selection are written to disk before MAC runs on any test pair of that family; then its test
  logs, a single evaluation (which must reproduce the selections), and live timing on an otherwise idle machine
  (300 random pairs per test set, full budget and both configurations on the same pairs, compatibility order; a family
  whose configurations are all certified as the full budget is not timed). All results are reported, favourable or not.

## Addendum B, amendment 1 (2026-10-23, 12:05, before any MAC run on a KITTI calibration or test pair)
MAC with FPFH on KITTI uses the compatibility cut-off 0.99 (the authors' Python implementation's rule, an edge needs
d < 0.1 tau, as indoors) instead of the C++ KITTI value 0.9. With 0.9 the clique search found up to 25 million maximal
cliques per run on KITTI fitting pairs (mean 143 s per full-budget run, up to 1,310 s; the graph reduction does not
trigger on these graphs), which puts the pre-registered KITTI evaluation (3,403 pairs and live timing) out of reach
on our machine (estimated two days of logs and live timing). On the 47 KITTI fitting pairs logged with 0.9, cut-off
0.99 registers exactly the same pairs (95.7 %, as SC2-PCR and TurboReg; no pair differs), with a mean of 7.5 s per
run and 80x fewer cliques. Only fitting pairs (kitti_train) had been processed; those logs are archived
(logs/mac_kitti_cut09/) and the KITTI family is restarted with the amended setting. FCGF on KITTI keeps 0.999.

# Protocol v3, addendum C: live timing on a GPU (pre-registered 2026-10-23, before any GPU run)

An additional measurement, not part of any evaluation: every configuration is already certified, and nothing is chosen,
fitted or certified on GPU results.
- Pairs: the samples of the CPU live timing (300 random pairs per test set, seed 0) of the ten timed test sets of
  SC2-PCR and TurboReg (fresh blind, both overlap parts; held-out scenes, both parts; KITTI raw drives; 3DMatch;
  3DLoMatch; KITTI odometry; FCGF 3DMatch; FCGF 3DLoMatch; FCGF on KITTI is certified as the full budget and not
  timed), and for MAC the fresh blind test (its maximal-clique search runs on the CPU, as in the authors' code).
- Implementations: PyTorch ports of SC2-PCR, TurboReg, MAC's graph stages, the compatibility ordering, the gate's
  signals and the CAB controller (gpu/cab_gpu.py), following the CPU code operation by operation (distances in double
  precision, graph products in single precision, TF32 disabled); the certified controllers and gates are exported as
  arrays whose probabilities equal the fitted classifiers' (gpu/export_bundle.py checks them to 1e-9 on every pair).
  The bundle's correspondences are recomputed single-threaded, as in the logs (with multi-threaded BLAS the last bits
  of the brute-force nearest-neighbour distances, used on KITTI and with FCGF, change and with them a few
  correspondences); checked: the recomputed gate signals equal the logged ones exactly. Checks on fitting pairs before
  the run: the ports reproduce the CPU stopping decisions and full-budget outcomes on 15 indoor pairs for all three
  estimators and on 15 KITTI pairs for TurboReg; SC2-PCR's local search ranks integer scores whose ties torch breaks
  differently from NumPy (2 of 15 KITTI decisions differ), and with NumPy's ranking the port reproduces the CPU
  estimates exactly (pose differences below 1e-8); the GPU runs keep torch's native ranking.
- Timing, as on the CPU: one process, the device synchronised around every run, the order of the runs rotated from
  pair to pair, five untimed warm-up pairs per set and estimator; the full budget and both certified configurations
  (CAB without the gate, the final method) on the same pairs; correspondences are inputs, as on the CPU.
- Reported, whatever they are: the GPU model, mean time per pair, the speed-up of each configuration over the full
  budget with scene-stratified bootstrap intervals, the recall of every run, and the agreement of the GPU stopping
  decisions and full-budget outcomes with the CPU logs (a few sorts can break ties differently on the GPU).

# Protocol v3, addendum C, amendment 1: MAC on every timed test set (2026-10-25, before any MAC GPU run beyond the fresh blind test)

So that all three estimators are compared on the same test sets, MAC is also timed on the GPU on the eight further test
sets on which its certified configurations are timed on the CPU: held-out scenes (both overlap parts), KITTI raw
drives, 3DMatch, 3DLoMatch, KITTI odometry, FCGF 3DMatch and FCGF 3DLoMatch (with FCGF on KITTI every configuration is
the full budget). Same pairs (the CPU live-timing samples), implementation, timing procedure and reporting as above;
MAC's maximal-clique search runs on the host CPU of the GPU machine, so these speed-ups measure that hybrid. Nothing
is chosen, fitted or certified on the results, and they are reported whatever they are. Bundles are exported
single-threaded, as above.

# Protocol v3, addendum D: MAC in the equal-time comparison (pre-registered 2026-10-26, before any MAC equal-time run on a test pair)

The equal-time comparison (main paper, Table 3 and Figure 1(a); supplementary 3DLoMatch table) was run for SC2-PCR and
TurboReg before the MAC addenda. It is completed for MAC with the same design. An additional measurement, not part of
any evaluation: nothing is chosen, fitted or certified on it, and CAB's MAC configuration is the final method
certified under addendum B, unchanged.
- Variants, as for the other estimators (`scripts/build_equal_time_logs.py --estimator mac`,
  `scripts/live_equal_time.py --estimators mac`): uniform random subsets and FastMAC-style sampling on the first- and
  second-order graph of N in {250, 500, 1000, 2000} correspondences (the same subsets: same seeds and signals), fixed
  budgets of the ratio and compatibility orders (offline: MAC's budget logs of addendum B), and, in place of fewer seeds
  (SC2-PCR) or fewer cliques (TurboReg), MAC's own cheaper setting: the Top-K clique selection of the authors' ablation
  (MAC paper, Table 5) with its two smallest values, K = 200 and 100, on all correspondences (`acpr.mac.mac(top_k=K)`:
  the K heaviest node-guided cliques become hypotheses). MAC runs with the indoor setting of addendum B. Checks on
  fitting pairs only (v2_fit): top_k=None reproduces MAC as used everywhere else exactly (5 pairs); Top-200 and
  Top-100 take 0.3-0.4 of the full run's time (graph construction is about 0.75 s of a 4-5 s run; the rest is the clique
  search and the hypotheses).
- Pairs and schedule, as for the other estimators: offline logs of every 2nd pair (uniform, FastMAC first order), every
  4th (FastMAC second order) and every 8th (Top-K) of the held-out scenes above 30 % overlap (v2_blind_hi, 1,046 pairs)
  and of 3DLoMatch (891 pairs), with 6 worker processes (replaced every 25 pairs, each starting with an
  untimed run); live timing, on an otherwise idle machine, of the same 300
  pairs of v2_blind_hi as for SC2-PCR and TurboReg: the full budget, the final method, every fixed budget and every
  variant, the order of the runs rotated from pair to pair (one worker process, replaced every 25 pairs because of
  igraph's open streams, each starting with an untimed full-budget run).
- Analysis: the code of the other estimators (`scripts/paper_assets.py`, equal_time), extended to MAC without other
  changes; MAC appears in Table 3, Figure 1(a), the 3DLoMatch table and every summary over estimators (e.g. the risk
  of uniform sampling in Figure 1(c)). Reported whatever it shows.
- Status of the data: MAC has run on these test pairs before (addendum B: every budget of both orderings and the
  certified configurations, offline and live); none of the variants above has run on a test pair.

# Protocol v3, addendum E: a simultaneous guarantee and a diagnosis of the gate's live overhead (pre-registered 2026-11-03, before either analysis is run)

Two analyses requested after an audit of the paper. Neither changes the final method, its selections or any published
number; both are reported whatever they show, as secondary analyses.

## E1. One guarantee for all certificates at once (offline, from the existing logs)
- Family: the M = 30 group-conditional certificates of the final method (families v3_indoor_fpfh, v2_indoor_fpfh,
  v2_kitti_fpfh, v2_indoor_fcgf, v2_kitti_fcgf; estimators SC2-PCR, TurboReg, MAC; compatibility and ratio order).
- Each is re-certified at delta / M = 0.1 / 30 (delta / (3 M) per group), so that by a union bound, with probability at
  least 0.9, every one of the 30 policies has risk at most 1 % in every difficulty group simultaneously (under the
  i.i.d. assumption within groups).
- Unchanged: the candidate of each certificate (ladder, classifier kind, group edges, chosen on the fitting pairs only),
  the calibration pairs, the fixed sequence of thresholds and the rule for ladders that cannot be certified. Only the
  level of the Learn-then-Test test changes. The gate is re-fitted on the re-certified policy as in protocol v3.
- Check before any test pair is used: at delta = 0.1 the procedure reproduces every published threshold.
- Evaluation: once, offline, on the 12 test sets (72 conditions), as the main evaluation: risk, non-inferiority and
  offline speed-up against the full budget. No live timing.

## E2. The gate's live overhead on the fresh blind pairs (timing only)
- The fresh blind test above 30 % overlap (v3_blind_hi), the same 300 random pairs (seed 0) as the published live run,
  SC2-PCR and TurboReg, on an otherwise idle machine, with the published harness (scripts/live_budget.py) and the same
  five jobs in rotating order (full, budget, budgetc, budget+v3, budgetc+v3), plus a sixth job: the final method
  (budgetc+v3) with timers around each component (gate signals, gate prediction, ordering, each estimator call, stage
  bookkeeping, controller prediction).
- Reported: whether the 40-48 ms median overhead of the published run (final method minus CAB without the gate, pairs
  not gated and stopping at the same stage) is reproduced, and its breakdown by component. The published live numbers
  stand as measured; nothing is chosen or changed on these results.

# Protocol v3, addendum F: live timing with passive OpenMP waiting (pre-registered 2026-11-04, before any run)

Addendum E traced the gate's live overhead to the classifier's OpenMP threads busy-waiting after each prediction and
competing with the estimator's BLAS threads; with OMP_WAIT_POLICY=PASSIVE the penalty disappeared on development pairs.
This addendum re-times the final method with that runtime setting. Nothing is fitted, chosen or certified; the
configurations and their stopping decisions are unchanged.
- Pairs and harness: the fresh blind test (v3_blind_hi and v3_blind_lo), the same 300 random pairs per part (seed 0)
  and the same harness as the published live runs (scripts/live_budget.py logic, written to audit/), on an otherwise
  idle machine, with OMP_WAIT_POLICY=PASSIVE set for the whole process (full budget and every configuration alike).
- Jobs as in the published runs: SC2-PCR and TurboReg: full, budget, budgetc, budget+v3, budgetc+v3; MAC: full,
  budgetc, budgetc+v3; rotating order.
- Reported whatever they show, next to the published numbers, which stay the pre-registered measurement: speed-up of
  the final method over the full budget (ratio of mean times, scene-stratified and scene-resampled intervals), its
  speed-up over CAB without the gate, and the agreement of stopping decisions with the offline ones.

# Protocol v3, addendum G: the final method with fresh calibration, on a fresh blind test (pre-registered 2026-11-04, before any v4 calibration or blind pair is processed)

Purpose: remove the reuse of the protocol-v2 calibration pairs, which also served while the final method was developed.
The final method is re-fitted and calibrated on data that nothing has used for calibration before, and tested once on
pairs that nothing has processed.
- Data: the split of protocol v4 (scripts/make_splits_v4.py, generated 2026-10-22 from metadata only; never executed):
  fitting v4_fit (2,943 already-logged pairs of pool scenes), calibration v4_cal (6,000 pairs that appear in no log),
  blind test v4_blind_hi (1,290) and v4_blind_lo (617) from scenes disjoint from fitting and calibration, pairs that
  appear in no log. Checked on 2026-11-04 against all 157 log files: no v4_cal or v4_blind pair appears in any of them.
  The fitting pairs' MAC stages are copied from earlier logs (2,918 pairs) or computed (25).
- Method: the final method of protocol v3, unchanged: classifier kind chosen on the fitting pairs (out of fold),
  ladders, group-conditional Learn-then-Test (eps = 1 %, delta = 0.1, G = 3), choose-then-certify, gate trained on
  fitting + calibration pairs. Not v4's candidate space. SC2-PCR, TurboReg and MAC; compatibility order (the method)
  and ratio order (reported).
- Order: logs and gate signals of v4_fit and v4_cal; every selection written to disk (--no-tests); only then the blind
  logs; one evaluation, which must reproduce the selections (check_same_selection.py); then live timing on an
  otherwise idle machine: 300 random pairs per part (seed 0), full budget and the final method on the same pairs,
  rotating order, default OpenMP setting as in the published runs.
- Reported whatever it shows, next to the protocol-v3 results: recall, non-inferiority, risk, offline and live
  speed-up. This is a second blind test of the final method with independent calibration; protocol v3's results stand.

## Addendum G, amendment 1 (2026-11-04, before any v4 calibration or blind pair was processed)
A validation of the pipeline found that the v4 split draws its calibration pairs and its fitting pairs from the same 40
pool scenes, so the controller would be fitted on the scenes it is calibrated on, unlike protocols v2 and v3, whose
fitting and calibration scenes are disjoint. Amended split (scripts/make_splits_g.py, metadata only): the 40 scenes are
permuted with numpy.random.default_rng(20261104) and assigned to calibration until their v4 calibration pairs number at
least 3,000 (protocol v2's calibration size): calibration v4g_cal = 3,034 never-processed pairs of 24 scenes; fitting
v4g_fit = the 1,298 already-logged v4 fitting pairs of the other 16 scenes. The blind test is unchanged (v4_blind_hi,
v4_blind_lo, 15 scenes disjoint from both). Everything else as in addendum G. Before any fresh pair, a dry run repeats
every log builder on two already-logged fitting pairs and checks that their outcomes are reproduced. Runs start only
on mains power (addendum F was stopped and restarted from the beginning because it had been timing on battery; none of
its results had been looked at).

# Protocol v3, addendum H: controls requested by a mock review (pre-registered 2026-11-14, before any of H1-H4 is computed)

A mock review of the paper asked for controls of the method's components. Nothing below changes the final
method, its selections or any published number; every analysis is secondary and reported whatever it shows. No pair
that was never processed is used: all analyses read existing per-pair logs, except H4, which times estimators on
test pairs already processed (the 300 pairs of the published live run).

Already computed before this addendum, from published evaluations only (no configuration chosen or certified):
the speed-up of the final method with the ratio order on the fresh blind test (part of the 72 published conditions),
and the median rotation/translation errors of the final method against the full budget on the fresh blind pairs above
30 % overlap (audit/review_pose_accuracy.py, an offline replay of the published stopping decisions).

## H1. A simple stopping rule in place of the learned controller
- Rule: after stage k, stop when the number of all N correspondences explained by the stage-k estimate (residual
  < 10 cm, the logged `inliers_all`) is at least t. Fixed sequence, conservative to aggressive:
  t = inf, 2000, 1500, 1000, 800, 600, 500, 400, 300, 250, 200, 150, 120, 100, 80, 60, 50, 40, 30, 25, 20, 15, 10.
  Secondary: the same rule on the inliers within the stage's own input (`inliers`).
- Everything else as the final method of each estimator: its selected ladder, the compatibility order, the
  calibration pairs and Learn-then-Test (exact binomial, fixed sequence, eps = 1 %). Two certificates: marginal (one
  threshold, delta = 0.1) and group-conditional (the final method's group edges, one threshold per group at
  delta / 3). Each without a gate and behind the final method's gate (the same fitted gate, the same gated pairs).
- Families and test sets: v3_indoor_fpfh (fresh blind test both parts, held-out scenes both parts, 3DMatch,
  3DLoMatch) and v4_indoor_fpfh (second blind test, both parts, with addendum G's fitting, calibration and gate);
  SC2-PCR, TurboReg, MAC. Reported next to the final method: recall, risk, non-inferiority (scene bootstrap, the
  published margins), offline speed-up.

## H2. Group-conditional against marginal calibration at matched risk
- Fixed candidate per estimator and family: the final method's ladder, classifier kind and p_now scores; the final
  method's gate (same gated pairs) for every scheme. Only the calibration changes.
- Schemes: group-conditional at delta / 3 per group (the method), group-conditional at delta per group (no union
  bound; isolates its conservativeness), marginal at delta (one threshold on p_now).
- eps in {0.25, 0.5, 1, 2} %, delta = 0.1. Families v4_indoor_fpfh (second blind test, primary) and v3_indoor_fpfh
  (fresh blind test). Reported: realized risk, largest group risk, offline speed-up, for every (scheme, eps).

## H3. Bookkeeping from published evaluations
- Realized risk per difficulty group for MAC on every test set where its calibration cuts (the published 60 groups
  cover SC2-PCR and TurboReg only); exact one-sided 95 % (Clopper-Pearson) upper bounds of the risk for every row of
  the blind-test tables (fresh and second blind test). Re-readings; nothing is chosen.
- Sensitivity of the ordering to m in {50, 100, 200} and P in {250, 500, 1000} on the validation pairs (`val`, never
  a test pair): true inliers among the first 250 and 500, and our SC2-PCR's success at N = 500 on 300 random
  validation pairs (seed 0).

## H4. An official implementation (timing on the published live pairs)
- Official SC2-PCR (github.com/ZhiChen902/SC2-PCR, commit 19961ea, `Matcher.SC2_PCR` with the official 3DMatch
  settings: d_thre 0.1, inlier_threshold 0.1, nms_radius 0.1, ratio 0.2, k1 30, k2 20, num_iterations 10,
  max_points 8000; utils/SE3.py from PointDSC as its README requires), PyTorch on the CPU, default threads.
- Pairs: the same 300 random pairs (seed 0) of v3_blind_hi as the published live run, the same correspondences
  (FPFH, Lowe-ratio sorted, N <= 4,000) and the same harness logic (scripts/live_budget.py), on mains power and an
  otherwise idle machine. Jobs in rotating order: official full budget; official first 500 by our order (ordering
  timed); the final method of SC2-PCR (budgetc+v3) wrapping the official estimator, with the published controller,
  thresholds and gate (not recalibrated); our full budget; the published final method.
- Reported whatever it shows: mean live times, speed-ups over each full budget, recall of every job, and the losses of
  the final method wrapping the official estimator against the official full budget (not covered by any certificate,
  since the controller was calibrated on our implementation).
