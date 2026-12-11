
<div align="center">

<a href="https://cab3d.github.io/"><img src="assets/readme/title.svg" alt="Not All Pairs Need All Correspondences" width="680"></a>

<h3>Correspondence-Adaptive Budgets with Calibrated Risk for Robust Point Cloud Registration</h3>

<a href="https://es.linkedin.com/in/aleixfrancia">Aleix Francia Albert</a><sup>1</sup>&emsp;&emsp;<a href="https://ch.linkedin.com/in/neil-de-la-fuente/es">Neil De La Fuente</a><sup>2</sup>

<sup>1</sup> Independent researcher &nbsp;·&nbsp; <sup>2</sup> ETH Zürich

<img width="720" height="432" alt="cab3d-rose (1)" src="https://github.com/user-attachments/assets/1003e3d7-9458-4f59-bcaa-14602d270f62" />


<br>

**TL;DR** · CAB orders matches by geometric consistency, gives hard pairs the full budget, and tests growing prefixes
otherwise. Group-wise calibration bounds the missed full-budget registrations under within-group i.i.d. sampling.
Above 30 % overlap, CAB sped up three estimators by 1.68–2.71× on a CPU with non-inferior recall.

<br>

<a href="https://cab3d.github.io/"><img src="assets/readme/btn-project.svg" height="38" alt="Project Page"></a>
<a href="#citation"><img src="assets/readme/btn-arxiv.svg" height="38" alt="arXiv (coming soon)"></a>
<a href="#reproduce-the-papers-numbers-from-the-logs-fast-path"><img src="assets/readme/btn-reproduce.svg" height="38" alt="Reproduce"></a>
<a href="#benchmark-inputs"><img src="assets/readme/btn-logs.svg" height="38" alt="Per-pair logs"></a>

</div>

<p align="center">
  <a href="#installation">Installation</a> &nbsp;·&nbsp;
  <a href="#reproduce-the-papers-numbers-from-the-logs-fast-path">Reproduce the paper</a> &nbsp;·&nbsp;
  <a href="#full-rerun-from-the-data">Full rerun from the data</a> &nbsp;·&nbsp;
  <a href="#citation">Citation</a>
</p>

## Overview

Implementation and aggregate results for **CAB (correspondence-adaptive budgets)**. CAB makes robust point cloud registration
faster without changing the estimator, and bounds the share of pairs it loses.

Robust estimators such as SC²-PCR, TurboReg and MAC spend the same effort on every pair, but most pairs are already
registered from a small, well-ordered subset of their correspondences. CAB wraps an unchanged estimator:

- It runs the estimator on **growing budgets of correspondences** (250 → 4,000), ordered by mutual consistency.
- A learned **controller stops** as soon as it is confident; its classifier is chosen on the fitting pairs.
- A cheap **hardness gate** sends pairs that would only pay for extra stages straight to the full budget; it can only
  remove losses.
- The stopping rule is **calibrated** per difficulty group with Learn-then-Test on separate calibration pairs: with
  probability at least 90 %, at most 1 % of the pairs that the full estimator registers are lost.

All claims rest on **pre-registered protocols** ([PROTOCOL.md](PROTOCOL.md)). Each blind test set was evaluated
once, after every selection had been committed.

## Results

Live speed-up over the full-budget estimator, compatibility order, group-conditional calibration:

| Test set | SC²-PCR | TurboReg | MAC |
|---|---|---|---|
| Fresh scenes, overlap > 30 % (1,976 pairs; protocol v3) | 1.68× | 2.10× | 2.71× |
| Fresh scenes, overlap 10–30 % (647) | 1.01× | 1.05× | 1.06× |
| Fresh scenes, overlap > 30 %, on a GPU (Tesla T4, 300 pairs) | 1.78× | 1.98× | 3.44× |
| Second blind test with fresh calibration, overlap > 30 % (1,290; addendum G) | 1.77× | 1.85× | 2.39× |
| Second blind test, overlap 10–30 % (617) | 1.01× | 1.02× | 1.03× |

- **Recall:** every configuration is statistically non-inferior to the full budget.
- **Risk:** the realized risk is at most 1 % in all 72 test conditions of protocol v3, MAC included (at most 0.62 %),
  and at most 0.31 % on the second blind test.
- **GPU:** all three estimators were timed on all ten test sets (30 conditions). The stopping decisions equal the
  CPU's on at least 98 % of the pairs.
- **More:** earlier test sets (3DMatch, 3DLoMatch, KITTI, FCGF), ablations, equal-time comparisons and every
  configuration are in the paper and in [`results/`](results/).

## Repository layout

```
├── src/acpr/          the library: data loading, FPFH and FCGF correspondences, the SC²-PCR, TurboReg and MAC
│                      re-implementations, compatibility ordering, hardness gate, controllers, Learn-then-Test
├── scripts/           every experiment, analysis and figure script, indexed by role in scripts/README.md
│   └── explore/       exploration on development data only, after protocol v3
├── results/           aggregate selections, evaluation reports and plots
├── audit/             analysis code and aggregate reports for addenda E–H
├── gpu/               PyTorch estimators, bundle exporters and timing notebooks
├── assets/readme/     the title and buttons at the top of this README
├── PROTOCOL.md        the pre-registered protocols v2 and v3, addenda A–H and deviations
└── LICENSE
```

The scripts create `logs/`, `data/` and `paper/` (generated numbers, tables and figures); git ignores all three.

## Benchmark inputs

This repository contains source code, the evaluation protocol, aggregate results and plots.
It omits datasets, trained weights, per-pair logs and timings, split manifests, ground-truth poses
and GPU bundles. Use the official dataset sources below for inputs you are authorized to use.
Some paper scripts require these additional files. The repository has no log release asset.

## Installation

Python 3.11 or newer. The pinned versions in `requirements.txt` are those of the original runs (Python 3.13.3,
Windows 11, CPU only). The fast path below was also checked with them on macOS (Apple silicon, Python 3.13).

```bash
git clone https://github.com/cab3d/cab.git cab
cd cab
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .                   # editable: acpr finds logs/, data/ and results/ relative to its source tree
```

- **PyTorch** is only needed to prepare 3DMatch, to compute FCGF features and for the GPU timing:
  `pip install -e ".[prepare]"`.
- **macOS:** open3d needs `libusb` (`brew install libusb`). The fast path does not import open3d.
- **Shell scripts:** they use bash (Git Bash on Windows) and pick `.venv/` automatically; set `PYTHON=...` to use
  another interpreter.
- **Invocation:** scripts run with `python -I` (isolated mode), so they import the installed `acpr` package and nothing
  from the current directory.

## Smoke test

After installing, run the data-free example on the CPU. It checks correspondence ordering, the
hardness signals, registration against a known rigid transform, and calibration on synthetic outcomes.

```bash
python -I tests/smoke_registration.py
```

## Reproduce the paper's numbers from the logs (fast path)

The authors' historical workflow used per-pair logs and timing records from the original experiments.
To replay it, supply the matching records in `logs/` and `results/`. The data-free smoke test above can be run from this checkout alone.

```bash
# If you have an authorized copy of the original archive, import it and verify its SHA-256.
python -I scripts/download_logs.py --archive /path/to/logs-v4.0.zip
# Run after supplying the additional benchmark inputs used by the selected steps.
JOBS=4 bash scripts/reproduce.sh
```

`scripts/reproduce.sh` takes about 1.5 hours with `JOBS=6` on a 10-core Apple M-series laptop. The 64 selections take
about 40 minutes, each on one core, so more `JOBS` shortens this part. The supplementary studies take another 40 minutes,
mostly `evidence_v3.py`, and the paper's numbers and both checks take about 10 minutes. `--assets-only` skips the
selections and studies. It runs these steps:

1. **Selections.** Every calibrated selection of protocols v2 and v3 and addenda A–B (`scripts/select_ladder.py`):
   SC²-PCR, TurboReg and MAC, both orderings, with and without the gate, the worst-case variant and the component
   ablation.
2. **Supplementary studies:** calibration-set size, sensitivity to ε and the number of groups, and group-wise
   evidence.
3. **Paper assets.** `scripts/paper_assets.py` writes every number (`paper/numbers.tex`), table and figure.
4. **Two checks.**
   - `scripts/validate_numbers.py` re-computes the headline numbers independently from the raw logs and must print
     `no mismatches`.
   - `scripts/compare_results.py` checks that the regenerated `results/` reproduce every committed value. Newer code
     also writes a few bookkeeping fields, such as `fit_s_se`, so use this script rather than `git diff` to compare.

To run single steps, see [`scripts/README.md`](scripts/README.md). For example, the final method on the fresh blind
test:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -I scripts/select_ladder.py \
    --prefix budgetc --ladders extended --dataset v3_indoor_fpfh --controller auto --gate
# -> results/budget/ladder_selection_compat_ext_v3_indoor_fpfh_ctlauto_gate.{json,md}
```

`--prefix budget` selects the ratio order and `budgetc` the compatibility order. `--estimators mac` selects MAC,
`--rho 0.10` the worst-case variant, and dropping `--controller auto --gate` gives CAB without the gate (protocol v2).

**What the fast path covers.** The authors ran it with the original logs and benchmark files. Of the 7,653 values that the final
paper prints, 7,581 were regenerated identical and none differed. The remaining 72 need inputs that are not public:

| Inputs beyond the original logs | Why | How to get it |
|---|---|---|
| 63 GPU/CPU agreement percentages (`gpu.agree.*`) | they compare with the CPU decisions stored in the GPU bundle, which is not published | `paper_assets.py` reads them from `gpu_bundle/config.json` or `results/gpu/bundle_config.json` |
| 6 KITTI split sizes, 3 values of the qualitative figure | they read the datasets | prepare the data (below) |
| Addendum G (second blind test) and addendum H | the original v4.0 archive omits these runs | aggregate reports are available in `results/budget/*v4*`, `results/protocol_v3/NOTES.md` and `audit/` |
| Live speed-ups | wall-clock times of our machine (AMD Ryzen 7 5700U, 8 cores) | re-measure on an idle machine (below); operation counts (`ops_ratio`) are hardware-independent and reproduce exactly |

## Full rerun from the data

Expect several days on a laptop CPU. The log builders run 6 worker processes with single-threaded BLAS; run one
builder at a time. Datasets are not redistributed; the scripts download or prepare them from their official sources.

**1. Data**
- **3DMatch / 3DLoMatch.** You need Predator's preprocessed archive (`data.zip`, linked in the
  [OverlapPredator](https://github.com/prs-eth/OverlapPredator) README) and the pair lists of a
  [GeoTransformer](https://github.com/qinzheng93/GeoTransformer) clone (commit `e7a135a`).
  ```bash
  python -I scripts/prepare_3dmatch.py <data.zip> <GeoTransformer clone> data/3DMatch   # needs torch
  python -I scripts/precompute_val_info.py val
  python -I scripts/make_splits_v2.py                                                    # protocol v2 indoor splits
  ```
- **KITTI odometry.** Copy GeoTransformer's `data/Kitti/metadata/{train,val,test}.pkl` to `data/KITTI/metadata_raw/`.
  The fetch script downloads only the scans of the benchmark pairs, via HTTP range requests on the official velodyne
  archive, and voxelises them at 0.3 m.
  ```bash
  python -I -u scripts/kitti_fetch.py --all-train --threads 8
  python -I -u scripts/kitti_features.py --workers 4
  ```
- **KITTI raw drives (protocol v2).** Enumerate the raw drives outside odometry sequences 0–10 and split them. Then
  fetch only the scans of the pairs and refine the GPS/IMU poses by ICP.
  ```bash
  python -I -u scripts/kitti_raw_v2.py enumerate
  python -I -u scripts/kitti_raw_v2.py split
  python -I -u scripts/kitti_raw_v2.py fetch --threads 8
  python -I -u scripts/kitti_raw_v2.py fetch-odometry --threads 8   # odometry scans for the FCGF features
  ```
- **FCGF weights.** Put the official checkpoints linked in the [FCGF](https://github.com/chrischoy/FCGF) README in
  `third_party/fcgf_weights/`: `2019-08-16_19-21-47.pth` (3DMatch, 5 cm) and
  `KITTI-v0.3-ResUNetBN2C-conv1-5-nout32.pth`. A restricted unpickler (`acpr.safe_torch_load`) loads them, so no code
  inside a checkpoint runs.
- **FCGF verification (optional).** [SC²-PCR](https://github.com/ZhiChen902/SC2-PCR) released test features on Google
  Drive: file `1kRwuTHlNPr9siENcEMddCO23Oaq0cz-X` for 3DMatch and `1mT4stteKF2IVjUe-YWht67WtgaB5lMTN` for KITTI. Extract
  them to `data/FCGF/3DMatch/<scene>/cloud_bin_<i>_fcgf.npz` and `data/FCGF/KITTI/pair_<i>.npz`. Then
  `scripts/verify_fcgf.py 8` and `scripts/verify_fcgf_kitti.py` check that the re-implementation reproduces them
  in the original evaluation.

**2. Logs, selections and timing (protocol v2)**
```bash
python -I scripts/reuse_fit_logs_v2.py                              # fitting pairs already logged in the old training sample
bash scripts/run_v2_indoor_fpfh.sh > logs/v2_indoor_fpfh.log 2>&1   # FPFH logs: fitting top-up, calibration, blind test
bash scripts/run_v2_data.sh > logs/v2_data.log 2>&1                 # ICP ground truth, FPFH raw-drive logs, FCGF logs, equal-time logs
bash scripts/run_v2_analysis.sh > logs/v2_analysis.log 2>&1         # selections, studies, live timing (idle machine), re-timing
```
The development benchmarks also need the logs of the official test sets:
```bash
python -I -u scripts/validate_estimators.py 10 4000             # re-implementations vs published recall
python -I -u scripts/build_budget_logs.py --subset 3DMatch --workers 6 --order compat     # and 3DLoMatch; ratio order without --order
python -I -u scripts/build_budget_logs_kitti.py --select-thresholds --workers 6
python -I -u scripts/build_budget_logs_kitti.py --split train --workers 6                 # and val, calib, test
python -I -u scripts/build_equal_time_logs.py --subset 3DLoMatch --workers 6 --every 2
```

**3. Protocol v3: fresh blind test of the final method**
```bash
python -I scripts/make_splits_v3.py          # fresh blind scenes from the v2 fitting scenes; removes pairs seen in any earlier log
bash scripts/run_gate_features_v2.sh > logs/gate_features_v2.log 2>&1   # gate signals of every protocol-v2 split
bash scripts/run_v3.sh > logs/v3.log 2>&1    # v3 logs, gate signals, selections, live timing, re-timing
python -I scripts/gate_cost.py 100           # the gate's cost (signals, ordering, prediction), on development pairs
python -I -u scripts/live_equal_time.py --per-set 300 --subset v2_blind_hi --dataset v2_indoor_fpfh --method v3
```
`results/protocol_v3/NOTES.md` records the evaluation as it happened. This includes a re-run of the final method's
selections with consistent accounting of the gate's cost (`scripts/run_v3_reeval.sh`); its choices and per-pair
outcomes are identical.

**4. MAC on every family (addenda A, B, D)**
```bash
WORKERS=6 bash scripts/run_mac_families.sh > logs/mac_all.log 2>&1   # needs igraph
bash scripts/run_mac_equal_time.sh > logs/mac_equal_time.log 2>&1
```

**5. GPU timing (addendum C):** see [`gpu/README.md`](gpu/README.md).

**6. Addenda E–H:** `scripts/run_addendum_g.sh` and the scripts in [`audit/`](audit/). Each one's docstring names its
addendum.

**7. Live timing.** Wall-clock speed-ups depend on the machine; re-measure them on an otherwise idle machine with the
live steps of `run_v2_analysis.sh` and `run_v3.sh`. Their last step, `scripts/retime_stalls.py`, times again any pair
interrupted by a system stall (a run longer than ten times the median full-budget time); no pair of the v2 or v3 runs
needed it.

## Protocol notes

- **Pre-registration.** PROTOCOL.md was committed before any new data was downloaded, and each addendum before the
  runs or analyses it describes. The original research history records this order. This repository starts with a new snapshot. Each blind test set was evaluated once, after
  every selection was written to disk.
  - **Protocol v2:** CAB without the gate, on blind held-out 3DMatch training scenes and on KITTI raw drives outside the
    odometry benchmark.
  - **Protocol v3:** the final method, with the gate and the classifier choice, which were found afterwards on
    development data. It was tested once on 2,623 fresh indoor pairs. A leakage check removed 377 pairs seen in
    earlier logs before any of them was processed.
  - **Addenda A–D:** MAC as a third estimator on every family, GPU timing, and MAC in the equal-time comparison.
  - **Addendum E:** a simultaneous guarantee for all 30 certificates and a diagnosis of the gate's live overhead.
  - **Addendum F:** timing with passive OpenMP waiting.
  - **Addendum G:** fresh calibration and a second blind test.
  - **Addendum H:** component controls and matched-risk calibration.
- **Choose, then calibrate.** The ladder, the policy family and the difficulty groups are chosen on the fitting pairs
  only (5-fold out-of-fold controller scores). Only the chosen candidate is calibrated on the calibration pairs.
  Calibrating several candidates and keeping the cheapest would void the guarantee. An earlier version of this code
  did that; its results are kept in `results/budget/legacy_calibration_selection/`.
- **Development history.** Selections without the `v2_` / `v3_` prefix in `results/budget/` come from the first
  protocol. That protocol used the 3DMatch validation scenes for both design and calibration, and fitted FCGF on
  held-out test pairs. Its results are kept for transparency; the paper reports protocols v2 and v3.
- **Statistics.** Speed-up intervals use a scene-stratified bootstrap. Recall losses are tested for non-inferiority (a
  1 pp margin, 2 pp at low overlap). Paired comparisons use McNemar's exact test.
- **Cost accounting.** Every distinct computation is charged once, including the ordering, the gate's signals and
  prediction, and the FastMAC sampling signal. Live timing is the primary measure. Operation counts are
  hardware-independent and reproduce exactly from the logs.

## Citation

The paper is not public yet. Until it is, please cite this provisional entry (as on the
[project page](https://cab3d.github.io/)):

```bibtex
@unpublished{cab,
  title  = {Not All Pairs Need All Correspondences: Correspondence-Adaptive Budgets with Calibrated Risk for Robust Point Cloud Registration},
  author = {Francia Albert, Aleix and De La Fuente, Neil},
  note   = {Manuscript}
}
```

## License and acknowledgements

The code is released under the [MIT License](LICENSE). The excluded per-pair records, splits and KITTI raw ICP poses remain subject to the terms of
[3DMatch](https://3dmatch.cs.princeton.edu/) and [KITTI](https://www.cvlibs.net/datasets/kitti/) (CC BY-NC-SA 3.0).

The estimators and FCGF are re-implemented from the papers and the official code of
[SC²-PCR](https://github.com/ZhiChen902/SC2-PCR), [TurboReg](https://github.com/Laka-3DV/TurboReg),
[MAC](https://github.com/zhangxy0517/3D-Registration-with-Maximal-Cliques) and
[FCGF](https://github.com/chrischoy/FCGF). The data preparation uses
[OverlapPredator](https://github.com/prs-eth/OverlapPredator) and
[GeoTransformer](https://github.com/qinzheng93/GeoTransformer). We thank their authors for releasing their code.
