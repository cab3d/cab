#!/usr/bin/env bash
# Addenda F and G in sequence, on mains power only (timing on battery is throttled and the laptop may sleep).
# Usage: bash scripts/run_overnight.sh > logs/overnight.log 2>&1
cd "$(dirname "$0")/.."
on_ac() { [ "$(powershell.exe -NoProfile -Command '(Get-CimInstance Win32_Battery).BatteryStatus' | tr -d '\r')" != "1" ]; }
until on_ac; do echo "[$(date +%H:%M)] on battery, waiting for mains power"; sleep 60; done
echo "[$(date +%H:%M)] on mains power: addendum F"
rm -f audit/live_passive_status.txt
bash audit/run_live_passive.sh
echo "[$(date +%H:%M)] addendum G"
bash scripts/run_addendum_g.sh > logs/addendum_g.log 2>&1
echo "[$(date +%H:%M)] overnight done"
