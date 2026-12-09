"""Protocol v3, addendum F (pre-registered 2026-11-04): live timing of the fresh blind test with passive
OpenMP waiting. Same pairs (300 per part, seed 0), jobs and rotation as the published live runs (scripts/live_budget.py),
written to audit/ so that the published files are untouched. Run with OMP_WAIT_POLICY=PASSIVE in the environment.

Usage: OMP_WAIT_POLICY=PASSIVE python -I audit/live_passive.py <est>   ->  audit/live_passive_<est>.json
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import live_budget as L  # noqa: E402

SUBSETS, PER_SET = ("v3_blind_hi", "v3_blind_lo"), 300
PREFIXES = {"sc2": ["budget", "budgetc", "budget+v3", "budgetc+v3"], "turbo": ["budget", "budgetc", "budget+v3", "budgetc+v3"],
            "mac": ["budgetc", "budgetc+v3"]}


def main():
    est = sys.argv[1]
    assert os.environ.get("OMP_WAIT_POLICY", "").upper() == "PASSIVE", "run with OMP_WAIT_POLICY=PASSIVE"
    ds = L.make_dataset("v3_indoor_fpfh")
    prefixes = PREFIXES[est]
    ctrls = {pf: L.Controller(pf, est, "extended", ds) for pf in prefixes}
    rows = []
    for subset in SUBSETS:
        offline = {pf: {r["pair_id"]: r for r in B.load(subset, pf.split("+")[0])} for pf in prefixes}
        ids = set.intersection(*[set(v) for v in offline.values()])
        pairs = [p for p in ds.pairs(subset) if p.pair_id in ids]
        rng = np.random.default_rng(0)
        pairs = [pairs[i] for i in sorted(rng.choice(len(pairs), min(PER_SET, len(pairs)), replace=False))]
        for j, p in enumerate(pairs):
            jobs = ["full"] + prefixes
            jobs = jobs[j % len(jobs):] + jobs[: j % len(jobs)]
            row = {"est": est, "subset": subset, "pair_id": p.pair_id, "scene": p.scene, "run_order": jobs}
            row.update(L.time_pair(ds, est, ctrls, p, jobs, offline, subset))
            rows.append(row)
            if (j + 1) % 50 == 0:
                print(f"{est} {subset}: {j + 1}/{len(pairs)}", flush=True)
    (ROOT / "audit" / f"live_passive_{est}.json").write_text(json.dumps(rows, indent=1))
    L.summary(rows, ds, prefixes)
    print("done", est, flush=True)


if __name__ == "__main__":
    main()
