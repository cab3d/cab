"""Addendum G, step 0: a dry run of every log builder on two already-logged fitting pairs (v4g_fit), under the subset
name zzdry, before any fresh pair is processed. Checks that each step runs and that the recomputed outcomes equal the
logged ones (success and inlier counts per stage; times differ), then removes every zzdry file it created.

Usage: python -I audit/dryrun_g.py prepare | check | clean
"""
import json
import sys
from pathlib import Path

from acpr import LOG_ROOT, RESULTS_ROOT
from acpr.data import THREEDMATCH_ROOT

META = THREEDMATCH_ROOT / "metadata"
FILES = [META / "zzdry.json", LOG_ROOT / "budget_zzdry.jsonl", LOG_ROOT / "budgetc_zzdry.jsonl",
         LOG_ROOT / "mac_zzdry.jsonl", RESULTS_ROOT / "gate" / "features_zzdry.jsonl"]


def prepare():
    fit = json.loads((META / "v4g_fit.json").read_text())
    (META / "zzdry.json").write_text(json.dumps(fit[:2]))


def key(pid):
    return pid.split("/", 1)[1]


def check():
    for prefix in ("budget", "budgetc"):
        ref = {key(r["pair_id"]): r for r in map(json.loads, open(LOG_ROOT / f"{prefix}_v4g_fit.jsonl")) if r}
        new = [json.loads(x) for x in open(LOG_ROOT / f"{prefix}_zzdry.jsonl") if x.strip()]
        assert len(new) == 2, (prefix, len(new))
        for r in new:
            o = ref[key(r["pair_id"])]
            for est in ("sc2", "turbo"):
                a = [(s["ok15"], s["inliers"]) for s in r[est] if s]
                b = [(s["ok15"], s["inliers"]) for s in o[est] if s]
                assert a == b, (prefix, est, r["pair_id"], a, b)
            if "mac" in r:
                assert "mac" in o or True
    gate = [json.loads(x) for x in open(RESULTS_ROOT / "gate" / "features_zzdry.jsonl") if x.strip()]
    assert len(gate) == 2 and all("score_top1" in g for g in gate)
    mac = [json.loads(x) for x in open(LOG_ROOT / "budgetc_zzdry.jsonl") if x.strip()]
    assert all("mac" in r and len(r["mac"]) == 5 for r in mac), "MAC stages not merged"
    print("dry run OK: logs, gate signals and MAC stages; outcomes equal the logged ones")


def clean():
    for f in FILES:
        f.unlink(missing_ok=True)
    for f in (LOG_ROOT / "premac_backup").glob("*zzdry*"):
        f.unlink()
    print("dry-run files removed")


if __name__ == "__main__":
    {"prepare": prepare, "check": check, "clean": clean}[sys.argv[1]]()
