#!/usr/bin/env bash
# Fast path (README): regenerate every calibrated selection of protocols v2 and v3 and addenda A-B (SC2-PCR, TurboReg,
# MAC; ratio and compatibility order; with and without the gate; the worst-case variant; the component ablation), the
# supplementary analyses and every number, table and figure of the paper, from the per-pair logs alone (no dataset is
# needed). Then check them: scripts/validate_numbers.py re-computes the headline numbers independently from the logs,
# and scripts/compare_results.py checks that the regenerated results/ reproduce every committed value.
# Selections only read the logs (nothing is timed), so they run in parallel; each takes 0.5-7 minutes on one core.
# Usage: [JOBS=4] bash scripts/reproduce.sh              everything (downloads the logs first if they are missing)
#        bash scripts/reproduce.sh --assets-only         only the paper's numbers and the checks, from results/ as committed
# Writes the console output of every step to logs/reproduce/. Exit status 1 if any step fails or any check reports a
# difference.
set -uo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-$([ -x .venv/Scripts/python.exe ] && echo ./.venv/Scripts/python.exe || echo ./.venv/bin/python)}
JOBS=${JOBS:-4}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ACPR_KD_WORKERS=1  # single-threaded BLAS, as in the original runs
OUT=logs/reproduce
mkdir -p $OUT
: > $OUT/status.txt
stamp() { echo "[$(date +%H:%M:%S)] $*"; }

[ -f logs/budget_v3_fit.jsonl ] || $PY -I scripts/download_logs.py || { echo "could not get the logs"; exit 1; }

step() {  # name, command...: run in the foreground, record the outcome
  local name=$1; shift
  stamp "$name"
  if "$@" > $OUT/$name.txt 2>&1; then echo "ok      $name" >> $OUT/status.txt
  else echo "FAILED  $name (see $OUT/$name.txt)" | tee -a $OUT/status.txt; fi
}

sel() {  # name, select_ladder.py arguments: run in the background, at most JOBS at a time
  local name=$1; shift
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do sleep 2; done
  stamp "selection $name"
  ( if $PY -I scripts/select_ladder.py --ladders extended "$@" > $OUT/sel_$name.txt 2>&1
    then echo "ok      selection $name" >> $OUT/status.txt
    else echo "FAILED  selection $name (see $OUT/sel_$name.txt)" | tee -a $OUT/status.txt; fi ) &
}

if [ "${1:-}" != "--assets-only" ]; then
  V2="v2_indoor_fpfh v2_kitti_fpfh v2_indoor_fcgf v2_kitti_fcgf"
  for pf in budget budgetc; do  # ratio order, compatibility order
    for ds in v3_indoor_fpfh $V2; do
      sel ${ds}_${pf}           --prefix $pf --dataset $ds                                        # CAB without the gate
      sel ${ds}_${pf}_final     --prefix $pf --dataset $ds --controller auto --gate               # the final method
      sel ${ds}_${pf}_mac       --prefix $pf --dataset $ds --estimators mac                       # addenda A, B
      sel ${ds}_${pf}_final_mac --prefix $pf --dataset $ds --estimators mac --controller auto --gate
    done
    for ds in $V2; do
      for rho in 0.10 0.25; do sel ${ds}_${pf}_rho$rho --prefix $pf --dataset $ds --rho $rho; done  # worst-case variant
    done
  done
  for ds in $V2; do  # component ablation (compatibility order)
    sel ${ds}_budgetc_ctlauto --prefix budgetc --dataset $ds --controller auto
    sel ${ds}_budgetc_gate    --prefix budgetc --dataset $ds --gate
  done
  wait
  step calibration_size $PY -I scripts/calibration_size.py
  step sensitivity      $PY -I scripts/sensitivity.py
  step evidence_extra   $PY -I scripts/evidence_extra.py
  step evidence_v3      $PY -I scripts/evidence_v3.py
fi
step paper_assets     $PY -I scripts/paper_assets.py
step validate_numbers $PY -I scripts/validate_numbers.py
grep -E "^(MISMATCH|MISSING|STALL)" $OUT/validate_numbers.txt | head -20
tail -1 $OUT/validate_numbers.txt
if ! tail -1 $OUT/validate_numbers.txt | grep -q "no mismatches"; then
  echo "FAILED  validate_numbers reports differences" >> $OUT/status.txt
fi
step compare_results  $PY -I scripts/compare_results.py
tail -1 $OUT/compare_results.txt
echo
if grep -q FAILED $OUT/status.txt; then grep FAILED $OUT/status.txt; echo "reproduction: FAILED"; exit 1; fi
echo "reproduction: $(grep -c '^ok' $OUT/status.txt) steps ok; numbers in paper/numbers.tex, tables and figures in paper/"
