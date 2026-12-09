"""Follow-up of addendum E2 on development pairs only (3DMatch test pairs; no blind pair): why does the estimator run
slower after the gate? The first stage (N = 500, compatibility order) of SC2-PCR is timed on the same input right after
  none     a full-budget run (as CAB without the gate, whose ordering comes before its first stage)
  signals  the gate's signals
  predict  the gate's classifier prediction (boosted trees, OpenMP)
  both     signals and prediction (the final method)
in rotating order, 30 pairs x 5 repetitions. Usage: python -I audit/gate_overhead_cause.py
"""
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import live_budget as L  # noqa: E402
from acpr.gate import FEATURES, signals  # noqa: E402

clock = time.perf_counter


def main():
    ds = L.make_dataset("v2_indoor_fpfh")
    ctrl = L.Controller("budgetc+v3", "sc2", "extended", ds)
    fn, kw = L.FNS["sc2"], ds.kwargs("sc2")
    pairs = ds.pairs("3DMatch")
    rng = np.random.default_rng(7)
    pairs = [pairs[i] for i in sorted(rng.choice(len(pairs), 30, replace=False))]
    conds = ["none", "signals", "predict", "both"]
    res = {c: [] for c in conds}
    for j, p in enumerate(pairs):
        rp, rf, sp, sf = ds.features_pair(p)
        P, Q, ratio = ds.corr(sp, sf, rp, rf)
        P, Q, ratio = P[:4000], Q[:4000], ratio[:4000]
        sig, perm = signals(P, Q, ratio, ds.compat_thr, return_order=True)
        x = [[sig[f] for f in FEATURES]]
        Po, Qo = P[perm][:500], Q[perm][:500]
        for rep in range(5):
            for c in conds[(j + rep) % 4:] + conds[: (j + rep) % 4]:
                fn(P, Q, **kw)  # a full run before, as in the harness (other jobs run between)
                if c in ("signals", "both"):
                    signals(P, Q, ratio, ds.compat_thr, return_order=True)
                if c in ("predict", "both"):
                    ctrl.gate.predict(x)
                t0 = clock()
                fn(Po, Qo, **kw)
                res[c].append(clock() - t0)
    base = np.median(res["none"])
    for c in conds:
        print(f"{c:8s} first stage median {1e3 * np.median(res[c]):6.1f} ms  (+{1e3 * (np.median(res[c]) - base):5.1f})")
    print("gate kind:", ctrl.gate.kind)


if __name__ == "__main__":
    main()
