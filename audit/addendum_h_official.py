"""Protocol v3, addendum H4 (pre-registered in PROTOCOL.md on 2026-11-14): the official SC2-PCR, timed live.

Official code: third_party/sc2pcr_official (github.com/ZhiChen902/SC2-PCR, commit 19961ea, read before use),
Matcher.SC2_PCR with the official 3DMatch settings, PyTorch on the CPU with default threads; its utils/SE3.py comes
from PointDSC (third_party/pointdsc_utils_official), as the official README requires. Neither is modified.

Pairs: the 300 pairs of the published live run on the fresh blind test above 30 % overlap (SC2-PCR,
results/budget/live_budget_compare_ext_v3_indoor_fpfh_v3.json), the same correspondences and harness logic as
scripts/live_budget.py. Jobs per pair, in rotating order:
  off_full   official SC2-PCR on all N (<= 4,000) correspondences, Lowe-ratio order
  off_500    our ordering + official SC2-PCR on the first 500 (all N if N <= 500)
  off_cab    the published final method of SC2-PCR (controller, thresholds, gate: not recalibrated) wrapping the
             official estimator
  our_full   our SC2-PCR, full budget
  our_cab    the published final method (our SC2-PCR)
Run on mains power, on an otherwise idle machine.

Usage: python -I audit/addendum_h_official.py
Writes audit/addendum_h_official.json
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import live_budget as L  # noqa: E402
from acpr import analysis as A  # noqa: E402
from acpr import RESULTS_ROOT  # noqa: E402
from acpr.estimators import compat_order, sc2_pcr  # noqa: E402

import torch  # noqa: E402

OFFICIAL = [str(ROOT / "third_party" / "sc2pcr_official"), str(ROOT / "third_party" / "pointdsc_utils_official")]
sys.path[:0] = OFFICIAL
from SC2_PCR import Matcher  # noqa: E402  (official code)
del sys.path[:len(OFFICIAL)]

MATCHER = Matcher(inlier_threshold=0.10, num_node="all", use_mutual=False, d_thre=0.10, num_iterations=10,
                  ratio=0.2, nms_radius=0.10, max_points=8000, k1=30, k2=20)  # config_json/config_3DMatch.json


def official(P, Q, **_):
    """The official estimator on correspondences (P source, Q target), as (T, info) like our estimators."""
    with torch.no_grad():
        src = torch.from_numpy(np.ascontiguousarray(P, dtype=np.float32))[None]
        tgt = torch.from_numpy(np.ascontiguousarray(Q, dtype=np.float32))[None]
        T = MATCHER.SC2_PCR(src, tgt)[0].double().numpy()
    res = np.linalg.norm(P @ T[:3, :3].T + T[:3, 3] - Q, axis=1)
    return T, {"inliers": int((res < 0.10).sum()), "ops": 0}


def main():
    ds = L.make_dataset("v3_indoor_fpfh")
    subset = "v3_blind_hi"
    pub = json.loads((RESULTS_ROOT / "budget" / "live_budget_compare_ext_v3_indoor_fpfh_v3.json").read_text())
    ids = [r["pair_id"] for r in pub if r["est"] == "sc2" and r["subset"] == subset]
    by_id = {p.pair_id: p for p in ds.pairs(subset)}
    pairs = [by_id[i] for i in ids]
    assert len(pairs) == 300
    ctrl = L.Controller("budgetc+v3", "sc2", "extended", ds)
    offline = {r["pair_id"]: r for r in L.B.load(subset, "budgetc")}
    jobs0 = ["off_full", "off_500", "off_cab", "our_full", "our_cab"]
    print(f"torch threads {torch.get_num_threads()}", flush=True)
    rows = []
    for j, p in enumerate(pairs):
        info = ds.info(p)
        rp, rf, sp, sf = ds.features_pair(p)
        P, Q, ratio = ds.corr(sp, sf, rp, rf)
        n = min(P.shape[0], 4000)
        P, Q, ratio = P[:n], Q[:n], ratio[:n]
        if j == 0:  # untimed warm-up of both implementations
            official(P, Q), sc2_pcr(P, Q)
        jobs = jobs0[j % len(jobs0):] + jobs0[: j % len(jobs0)]
        row = {"pair_id": p.pair_id, "scene": p.scene, "N": n, "run_order": jobs}
        for job in jobs:
            t0 = time.perf_counter()
            stop = None
            if job == "off_full":
                T, _ = official(P, Q)
            elif job == "our_full":
                T, _ = sc2_pcr(P, Q)
            elif job == "off_500":
                if n > 500:
                    perm, _ = compat_order(P, Q, thr=ds.compat_thr)
                    T, _ = official(P[perm[:500]], Q[perm[:500]])
                else:
                    T, _ = official(P, Q)
            else:
                T, stop = ctrl.run(official if job == "off_cab" else sc2_pcr, P, Q, ratio, info, p)
            secs = time.perf_counter() - t0
            row[job] = {"s": secs, "ok": ds.ok(p, T, info), "stop": stop}
        row["our_cab"]["offline_stop"] = ctrl.offline_stop(offline[p.pair_id], subset)
        rows.append(row)
        if (j + 1) % 25 == 0:
            print(f"{j + 1}/300", flush=True)
    (ROOT / "audit" / "addendum_h_official.json").write_text(json.dumps(rows, indent=1))
    sc = np.array([r["scene"] for r in rows])
    t = {k: np.array([r[k]["s"] for r in rows]) for k in jobs0}
    ok = {k: np.array([r[k]["ok"] for r in rows]) for k in jobs0}
    for k in jobs0:
        print(f"{k:9s} mean {1e3 * t[k].mean():7.1f} ms  median {1e3 * np.median(t[k]):7.1f} ms  RR {100 * ok[k].mean():5.1f} %")
    for a, b in (("off_full", "off_500"), ("off_full", "off_cab"), ("our_full", "our_cab"), ("our_full", "off_full")):
        bs = A.stratified_bootstrap(lambda i: t[a][i].mean() / t[b][i].mean(), sc, B=2000, seed=1)
        print(f"speed-up {b} over {a}: {t[a].mean() / t[b].mean():.2f}x [{np.quantile(bs, .025):.2f}, "
              f"{np.quantile(bs, .975):.2f}]  losses {int((ok[a] & ~ok[b]).sum())}  gains {int((~ok[a] & ok[b]).sum())}")
    st = np.array([r["off_cab"]["stop"] for r in rows])
    print("off_cab stops (-1 gated, 0 stage 1, 1 full):", {int(k): int((st == k).sum()) for k in np.unique(st)})
    agree = np.mean([r["our_cab"]["stop"] == r["our_cab"]["offline_stop"] for r in rows])
    print(f"our_cab live/offline stop agreement {100 * agree:.0f} %")


if __name__ == "__main__":
    main()
