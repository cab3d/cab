# Scripts

Every script runs from the repository root with the installed `acpr` package (`pip install -e .`), as
`python -I scripts/<name>.py`; each one documents its arguments in its docstring. The shell scripts are the pipelines
that were run, kept as they ran (several wait for an earlier stage's log before starting); set `PYTHON=...` to choose
the interpreter, otherwise they use `.venv/`.

Files stay where the pre-registered protocol ([PROTOCOL.md](../PROTOCOL.md)) and the run notes refer to them, so this
index groups them by role instead of by folder.

## Fast path: from the per-pair logs to the paper's numbers (no datasets needed)

| Script | Role |
|---|---|
| `download_logs.py` | imports a user-supplied v4.0 log archive into `logs/` after verifying its SHA-256 |
| `select_ladder.py` | the method: choose ladder and stopping policy on the fitting pairs, calibrate (Learn-then-Test) on the calibration pairs, evaluate once on the test pairs; writes `results/budget/ladder_selection*.{json,md}` |
| `analyze_budget.py` | shared log loading, cost accounting and statistics (imported by the others) |
| `calibration_size.py`, `sensitivity.py`, `evidence_extra.py`, `evidence_v3.py` | supplementary checks of the guarantee (calibration-set size, risk level and number of groups, group-wise and worst-case risk, per-scene results) |
| `fcgf_scene_disjoint.py`, `evaluate_transfer.py` | FCGF: scene-disjoint cross-fitting and transfer of FPFH-calibrated configurations |
| `paper_assets.py` | every number (`paper/numbers.tex`), table and figure of the paper, from `results/` and `logs/` |
| `validate_numbers.py` | independent re-computation of the headline numbers from the raw logs; prints `MISMATCH` lines |
| `compare_results.py` | checks that regenerated `results/` files reproduce every committed value |
| `check_same_selection.py` | checks that a selection run with its test sets equals the one written before any test pair was processed |

## Data preparation (needs the datasets)

| Script | Role |
|---|---|
| `prepare_3dmatch.py`, `precompute_val_info.py` | 3DMatch / 3DLoMatch fragments and pair lists from Predator's archive and a GeoTransformer clone |
| `make_splits_v2.py`, `make_splits_v3.py`, `make_splits_v4.py`, `make_splits_g.py`, `v3_unseen_pairs.py` | the pre-registered indoor splits of protocols v2, v3, v4 and addendum G, and the leakage check of protocol v3 |
| `kitti_fetch.py`, `kitti_features.py` | KITTI odometry: fetch only the benchmark's scans (HTTP range requests) and their FPFH features |
| `kitti_raw_v2.py` | KITTI raw drives outside odometry sequences 0–10: enumerate, split, fetch, ICP ground truth |
| `verify_fcgf.py`, `verify_fcgf_kitti.py` | check the PyTorch FCGF re-implementation against released features |
| `fetch_ranged.sh` | resumable download of a public Google Drive file |

## Per-pair logs (needs the datasets; days on a CPU)

| Script | Role |
|---|---|
| `build_budget_logs.py`, `build_budget_logs_kitti.py`, `build_budget_logs_fcgf.py`, `build_logs_v2.py` | budget logs of SC²-PCR and TurboReg on every split |
| `build_mac_logs.py`, `merge_mac_logs.py` | MAC's stages, merged into the budget logs (addenda A, B) |
| `reuse_fit_logs_v2.py` | copies already-logged fitting pairs into the protocol-v2 fitting logs |
| `gate_features.py`, `gate_cost.py` | the hardness gate's signals for every split, and its measured cost |
| `build_equal_time_logs.py` | cheaper variants of each estimator for the equal-time comparison |
| `validate_estimators.py` | the SC²-PCR and TurboReg re-implementations against their published recall |
| `split_fcgf_cal.py` | splits the held-out FCGF pool into fitting and calibration parts |

## Live timing (wall clock; idle machine)

| Script | Role |
|---|---|
| `live_budget.py` | the full budget against CAB, single process, on 300 random test pairs per set |
| `live_equal_time.py` | every equal-time variant on the same pairs |
| `retime_stalls.py` | times again any pair whose measurement was interrupted by a system stall |

## Pipelines that were run (bash)

| Script | Stage |
|---|---|
| `run_v2_indoor_fpfh.sh`, `run_v2_data.sh`, `run_v2_analysis.sh` | protocol v2: logs, selections, live timing |
| `run_gate_features_v2.sh`, `run_v3.sh`, `run_v3_reeval.sh`, `run_v3_equal_time.sh`, `run_ablation_v3.sh` | protocol v3: gate signals, fresh blind test, re-evaluation with consistent gate accounting, equal-time, ablation |
| `run_mac_families.sh` (`run_mac_all.sh`, its first version), `run_mac_equal_time.sh` | MAC on every family (addenda A, B) and in the equal-time comparison (addendum D) |
| `run_addendum_g.sh`, `run_overnight.sh` | addendum G (fresh calibration, second blind test); `run_overnight.sh` checks mains power with PowerShell (Windows only) |
| `run_budget_final.sh`, `run_paper_final.sh`, `run_fcgf_recal.sh`, `run_after_selection_fix.sh`, `run_live_300.sh` | the first protocol (development history; its results are kept for transparency) |

## Design studies and the first protocol (development history)

| Script | Role |
|---|---|
| `ordering_study.py`, `ordering_study_fast.py`, `ordering_study_anchors.py` | which correspondence ordering fills a small budget best (3DMatch validation scenes) |
| `budget_figure.py` | the insight figure of the budget study |
| `build_search_logs.py`, `analyze.py`, `combined_figure.py`, `live_benchmark.py`, `precheck.py`, `verify_basins.py`, `run_followups.sh` | supplementary: certified adaptive pose search (CAPS) |
| `summarize_budget_final.py` | summary of the first protocol's budget results |
| `explore/` | exploration on development data only after protocol v3 (summarised in `results/explore/SUMMARY.md`) |

The analyses of addenda E–H (simultaneous guarantee, gate overhead, passive OpenMP timing, the second blind test and
the mock-review controls) are in [`audit/`](../audit/).
