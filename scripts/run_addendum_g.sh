#!/usr/bin/env bash
# Protocol v3, addendum G and its amendment 1 (PROTOCOL.md): the final method re-fitted and calibrated on the v4 split
# (fresh calibration pairs) and tested once on its fresh blind pairs. Every step resumes or is skipped if done.
# Usage: bash scripts/run_addendum_g.sh > logs/addendum_g.log 2>&1   (starts when addendum F's live timing has ended)
set -uo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-$([ -x .venv/Scripts/python.exe ] && echo ./.venv/Scripts/python.exe || echo ./.venv/bin/python)}
ONE="env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ACPR_KD_WORKERS=1"
fail() { echo "FAILED: $*"; echo "exit 1"; exit 1; }
until grep -q "ALL DONE" audit/live_passive_status.txt 2>/dev/null; do sleep 60; done
echo "[$(date +%H:%M)] addendum F finished, starting"

# 0. dry run of every log builder on two already-logged fitting pairs (no fresh pair), then cleaned up
$PY -I audit/dryrun_g.py prepare || fail "dry run prepare"
for o in ratio compat; do
  $ONE $PY -I -u scripts/build_budget_logs.py --subset zzdry --workers 2 --order $o || fail "dry run logs $o"
done
$ONE $PY -I -u scripts/gate_features.py --name zzdry --workers 2 || fail "dry run gate"
$ONE $PY -I -u scripts/build_mac_logs.py --subset zzdry --workers 2 || fail "dry run mac"
$PY -I scripts/merge_mac_logs.py zzdry || fail "dry run merge"
$PY -I audit/dryrun_g.py check || fail "dry run check"
$PY -I audit/dryrun_g.py clean || fail "dry run clean"

# 1. fitting and calibration logs (SC2-PCR, TurboReg: both orders; v4g_fit records already exist), gate signals, MAC
for o in ratio compat; do
  echo "[$(date +%H:%M)] logs v4g_cal $o"
  $ONE $PY -I -u scripts/build_budget_logs.py --subset v4g_cal --workers 6 --order $o || fail "logs v4g_cal $o"
done
for s in v4g_fit v4g_cal; do
  echo "[$(date +%H:%M)] gate signals $s"
  $ONE $PY -I -u scripts/gate_features.py --name $s --workers 6 || fail "gate $s"
done
for s in v4g_fit v4g_cal; do
  echo "[$(date +%H:%M)] MAC logs $s"
  $ONE $PY -I -u scripts/build_mac_logs.py --subset $s --workers 6 || fail "mac $s"
done
$PY -I scripts/merge_mac_logs.py v4g_fit v4g_cal || fail "merge fit/cal"

# 2. every selection written before any blind pair is processed
sel() {  # $1 prefix, $2 estimators, $3 extra flag
  $ONE $PY -I scripts/select_ladder.py --prefix $1 --ladders extended --dataset v4_indoor_fpfh --controller auto --gate \
    --estimators $2 ${3:-} > logs/sel_v4_indoor_fpfh_$1_$2${3:+_sel}.txt 2>&1
}
echo "[$(date +%H:%M)] selections (no tests)"
for pf in budget budgetc; do
  sel $pf sc2,turbo --no-tests & sel $pf mac --no-tests & wait
done
for c in "" "_compat"; do for e in "" "_mac"; do
  f=results/budget/ladder_selection${c}_ext_v4_indoor_fpfh_ctlauto_gate${e}_selection_only.json
  [ -f "$f" ] || fail "selection missing: $f"
done; done
echo "[$(date +%H:%M)] selections written"

# 3. blind logs, gate signals, MAC
for s in v4_blind_hi v4_blind_lo; do
  for o in ratio compat; do
    echo "[$(date +%H:%M)] logs $s $o"
    $ONE $PY -I -u scripts/build_budget_logs.py --subset $s --workers 6 --order $o || fail "logs $s $o"
  done
  $ONE $PY -I -u scripts/gate_features.py --name $s --workers 6 || fail "gate $s"
  $ONE $PY -I -u scripts/build_mac_logs.py --subset $s --workers 6 || fail "mac $s"
done
$PY -I scripts/merge_mac_logs.py v4_blind_hi v4_blind_lo || fail "merge blind"

# 4. the single evaluation, which must reproduce the selections
echo "[$(date +%H:%M)] evaluation"
for pf in budget budgetc; do
  sel $pf sc2,turbo & sel $pf mac & wait
done
for c in "" "_compat"; do for e in "" "_mac"; do
  f=results/budget/ladder_selection${c}_ext_v4_indoor_fpfh_ctlauto_gate${e}
  $PY -I scripts/check_same_selection.py "${f}_selection_only.json" "${f}.json" || fail "selection changed: $f"
done; done

# 5. live timing (idle machine, default OpenMP setting as in the published runs)
echo "[$(date +%H:%M)] live timing"
$PY -I -u scripts/live_budget.py --per-set 300 --prefixes budgetc+v3 --ladders extended --dataset v4_indoor_fpfh \
  --subsets v4_blind_hi,v4_blind_lo --estimators sc2,turbo || fail "live sc2,turbo"
$PY -I -u scripts/live_budget.py --per-set 300 --prefixes budgetc+v3 --ladders extended --dataset v4_indoor_fpfh \
  --subsets v4_blind_hi,v4_blind_lo --estimators mac || fail "live mac"
$PY -I scripts/retime_stalls.py || echo "retime_stalls returned non-zero"
echo "[$(date +%H:%M)] exit 0"
