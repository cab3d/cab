"""Protocol v3, addendum E2 (pre-registered 2026-11-03): the gate's live overhead on the fresh blind pairs.

The published live run, repeated with its harness and its 300 pairs (seed 0) of v3_blind_hi for SC2-PCR and TurboReg:
the five jobs (full, budget, budgetc, budget+v3, budgetc+v3) in rotating order, plus a sixth, the final method
(budgetc+v3) with timers around each component. Timing only; nothing is chosen or changed on the results.

Usage (otherwise idle machine): python -I audit/gate_overhead_blind.py  ->  audit/gate_overhead_blind.json
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import live_budget as L  # noqa: E402
from acpr.estimators import compat_order  # noqa: E402
from acpr.gate import FEATURES, signals  # noqa: E402

SUBSET, PER_SET = "v3_blind_hi", 300
JOBS = ["full", "budget", "budgetc", "budget+v3", "budgetc+v3", "instr"]
clock = time.perf_counter


class Timed(L.Controller):
    """Controller.run with a timer around each component (identical decisions)."""

    def run(self, fn, P, Q, ratio, info, pair):
        t = dict.fromkeys(("signals", "gate_pred", "order", "est", "stage_other", "traj", "ctrl"), 0.0)

        def timed_fn(*a, **k):
            s = clock()
            r = fn(*a, **k)
            t["est"] += clock() - s
            return r

        kw = self.ds.kwargs(self.est)
        N_all = P.shape[0]
        perm = None
        if self.gate is not None and self.gate.clf is not None:
            s = clock()
            sig, perm = signals(P, Q, ratio, self.ds.compat_thr, return_order=True)
            t["signals"] += clock() - s
            s = clock()
            gated = self.gate.predict([[sig[f] for f in FEATURES]])[0]
            t["gate_pred"] += clock() - s
            if gated:
                T, _ = timed_fn(P, Q, **kw)
                return T, -1, t
        if self.prefix == "budgetc" and L.BUDGETS[self.ladder[0]] < N_all:
            if perm is None:
                s = clock()
                perm, _ = compat_order(P, Q, thr=self.ds.compat_thr)
                t["order"] += clock() - s
            Po, Qo, ratio_o = P[perm], Q[perm], ratio[perm]
        else:
            Po, Qo, ratio_o = P, Q, ratio
        rec = {"N_all": N_all, self.est: [None] * 5}
        prev_T, group, prev_st = None, None, None
        for k, b in enumerate(self.ladder):
            n = min(L.BUDGETS[b], N_all)
            if prev_st is not None and n == prev_st["n"]:
                st = {**prev_st, "repeat": True, "ops": 0}
            else:
                if n >= N_all:
                    Po, Qo, ratio_o = P, Q, ratio
                s, e0 = clock(), t["est"]
                prev_T, st = L.stage_record(timed_fn, kw, P, Q, Po, Qo, ratio_o, n, prev_T, info, pair, self.ds)
                t["stage_other"] += (clock() - s) - (t["est"] - e0)
            prev_st = st
            rec[self.est][b] = st
            s = clock()
            traj = B.trajectory_ladder(rec, self.est, self.ladder[: k + 1])
            x = np.array([[traj[-1][f] for f in B.FEATURES]])
            t["traj"] += clock() - s
            s = clock()
            pn = float(self.clf_now.predict_proba(x)[0, 1])
            t["ctrl"] += clock() - s
            if group is None:
                group = int(np.searchsorted(self.edges, traj[0]["log_inl_all"], side="right"))
            if pn >= self.lams[group] or k == len(self.ladder) - 1:
                return prev_T, k, t
        return prev_T, len(self.ladder) - 1, t


def main():
    ds = L.make_dataset("v3_indoor_fpfh")
    rows = []
    for est in ("sc2", "turbo"):
        fn = L.FNS[est]
        ctrls = {pf: L.Controller(pf, est, "extended", ds) for pf in JOBS[1:5]}
        ctrls["instr"] = Timed("budgetc+v3", est, "extended", ds)
        prefixes = JOBS[1:5]
        offline = {pf: {r["pair_id"]: r for r in B.load(SUBSET, pf.split("+")[0])} for pf in prefixes}
        ids = set.intersection(*[set(v) for v in offline.values()])
        pairs = [p for p in ds.pairs(SUBSET) if p.pair_id in ids]
        rng = np.random.default_rng(0)
        pairs = [pairs[i] for i in sorted(rng.choice(len(pairs), min(PER_SET, len(pairs)), replace=False))]
        for j, p in enumerate(pairs):
            info = ds.info(p)
            rp, rf, sp, sf = ds.features_pair(p)
            P, Q, ratio = ds.corr(sp, sf, rp, rf)
            N_all = min(P.shape[0], 4000)
            P, Q, ratio = P[:N_all], Q[:N_all], ratio[:N_all]
            jobs = JOBS[j % len(JOBS):] + JOBS[: j % len(JOBS)]
            row = {"est": est, "pair_id": p.pair_id, "scene": p.scene, "run_order": jobs}
            for job in jobs:
                t0 = clock()
                if job == "full":
                    T, _ = fn(P, Q, **ds.kwargs(est))
                    stop, parts = None, None
                elif job == "instr":
                    T, stop, parts = ctrls[job].run(fn, P, Q, ratio, info, p)
                else:
                    (T, stop), parts = ctrls[job].run(fn, P, Q, ratio, info, p), None
                row[job] = {"s": clock() - t0, "ok": ds.ok(p, T, info), "stop": stop, "parts": parts}
            rows.append(row)
            if (j + 1) % 50 == 0:
                print(f"{est}: {j + 1}/{len(pairs)}", flush=True)
    (ROOT / "audit" / "gate_overhead_blind.json").write_text(json.dumps(rows, indent=1))
    # the published statistic: median extra time of the final method over CAB without the gate, on pairs not gated
    # that stop at the same stage (identical estimator work); and the breakdown of the instrumented runs
    for est in ("sc2", "turbo"):
        rs = [r for r in rows if r["est"] == est]
        same = [r for r in rs if r["budgetc+v3"]["stop"] not in (-1, None) and r["budgetc+v3"]["stop"] == r["budgetc"]["stop"]]
        ovh = 1e3 * np.median([r["budgetc+v3"]["s"] - r["budgetc"]["s"] for r in same])
        ovh_i = 1e3 * np.median([r["instr"]["s"] - r["budgetc"]["s"] for r in same])
        parts = {k: 1e3 * np.median([r["instr"]["parts"][k] for r in same]) for k in same[0]["instr"]["parts"]}
        base = {"order+est": 1e3 * np.median([r["budgetc"]["s"] for r in same])}
        print(f"{est}: {len(same)} pairs; overhead median {ovh:.1f} ms (instrumented run {ovh_i:.1f} ms); "
              f"instrumented parts (median ms) {', '.join(f'{k} {v:.1f}' for k, v in parts.items())}; "
              f"CAB without gate {base['order+est']:.1f} ms")


if __name__ == "__main__":
    main()
