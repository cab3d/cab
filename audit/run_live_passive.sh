#!/usr/bin/env bash
# Addendum F: live re-timing with passive OpenMP waiting, one estimator after the other (idle machine).
cd "$(dirname "$0")/.."
export OMP_WAIT_POLICY=PASSIVE
for est in sc2 turbo mac; do
  python -I audit/live_passive.py $est > audit/live_passive_$est.log 2>&1 || echo "FAILED $est" >> audit/live_passive_status.txt
done
echo "ALL DONE $(date +%H:%M)" >> audit/live_passive_status.txt
