"""Audit (2026-11-03): scene clustering of CAB's losses, from the existing logs only (no estimator is run, nothing is
timed; the final method's certified configurations are re-scored exactly as select_ladder.py scores them).

0. Consistency: the re-scored certification reproduces the selected thresholds and calibration risk, and the gated
   final method reproduces the published risk and offline speed-up on the fresh blind test (asserted).
1. Calibration (v2_cal, as certified: ungated): per-pair losses by scene, fragment and difficulty group; exact
   conditional test of homogeneity across scenes (the K losses permuted over the n pairs, Monte Carlo). Fresh blind
   test (gated final method): losses by scene, all three estimators.
2. Leave-one-scene-out recertification: the chosen candidate (ladder, classifier, controller, group edges) fixed,
   its group thresholds re-certified on v2_cal without each scene; certified thresholds, calibration risk, and
   offline speed-up and risk of the ungated policy on the development sets (held-out scenes of protocol v2 above and
   below 30 % overlap, 3DMatch, 3DLoMatch; not the blind test).
3. Scene-level bootstrap on the fresh blind test (resampling scenes, not pairs within scenes): recall difference
   full - CAB (offline, gated final method, all pairs) and live speed-up (the existing 300-pair live rows), next to
   the published within-scene bootstrap; per-scene sign counts.

Usage: python -I audit/cluster_checks.py   ->  audit/cluster_checks.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import select_ladder as S  # noqa: E402
from acpr import analysis as A  # noqa: E402

RB = ROOT / "results" / "budget"
FAM = "v3_indoor_fpfh"
DEV = ["v2_blind_hi", "v2_blind_lo", "3DMatch", "3DLoMatch"]
BLIND = ["v3_blind_hi", "v3_blind_lo"]
G = 3
N_PERM, N_BOOT = 100_000, 10_000


def fragments(pid):
    scene, pair = pid.rsplit("/", 1)
    a, b = pair.split("_")[:2]
    return (scene, a), (scene, b)


def homogeneity(loss, scenes, rng):
    """Exact conditional test that the losses are spread over the scenes as K draws without replacement from the n
    pairs would be (no scene effect). Statistics: chi-square of the scene counts and the largest scene count."""
    K, n = int(loss.sum()), len(loss)
    us, inv = np.unique(scenes, return_inverse=True)
    sizes = np.bincount(inv)
    exp = K * sizes / n

    def stats(idx):
        c = np.bincount(inv[idx], minlength=len(us))
        return float(((c - exp) ** 2 / np.maximum(exp, 1e-12)).sum()), int(c.max())

    obs = stats(np.flatnonzero(loss))
    if K == 0:
        return {"K": 0, "p_chi2": 1.0, "p_max": 1.0}
    sims = np.array([stats(rng.choice(n, K, replace=False)) for _ in range(N_PERM)])
    return {"K": K, "chi2": obs[0], "max_scene": obs[1],
            "p_chi2": float(np.mean(sims[:, 0] >= obs[0] - 1e-9)), "p_max": float(np.mean(sims[:, 1] >= obs[1]))}


def certify_groups(trv, ref, edges):
    """select_ladder.certify_choice, group-conditional branch, on the given calibration trajectories."""
    gv = S.groups_of(trv, edges)
    lams = []
    for gi in range(G):
        sub = [t for t, g in zip(trv, gv) if g == gi]
        items = [(lam, A.threshold_policy(sub, "p_now", lam)) for lam in B.LAMBDAS_P]
        idx, _ = A.ltt_select([p for p, _ in items], [o for _, o in items], ref[gv == gi], B.EPS, B.DELTA / G)
        lams.append(items[idx][0] if idx is not None else 1.01)
    return lams


def cluster_boot(num, den, scenes, rng):
    """Ratio sum(num)/sum(den) with scenes resampled with replacement: percentile 2.5/95/97.5 %."""
    us = np.unique(scenes)
    idx = [np.flatnonzero(scenes == s) for s in us]
    sn = np.array([num[i].sum() for i in idx])
    sd = np.array([den[i].sum() for i in idx])
    draw = rng.integers(0, len(us), (N_BOOT, len(us)))
    r = sn[draw].sum(1) / sd[draw].sum(1)
    return [float(np.quantile(r, q)) for q in (0.025, 0.95, 0.975)]


def main():
    D = S.DATASETS[FAM]
    logs = {"train": B.load(D["train"], "budgetc"), "val": B.load(D["val"], "budgetc"),
            **{t: B.load(t, "budgetc") for t in DEV + BLIND}}
    sel = json.loads((RB / f"ladder_selection_compat_ext_{FAM}_ctlauto_gate.json").read_text())
    sel_mac = json.loads((RB / f"ladder_selection_compat_ext_{FAM}_ctlauto_gate_mac.json").read_text())
    live = json.loads((RB / f"live_budget_compare_ext_{FAM}_v3.json").read_text()) + \
        json.loads((RB / f"live_budget_compare_ext_{FAM}_v3_mac.json").read_text())
    rng = np.random.default_rng(20261103)
    cal_sc = np.array([r["scene"] for r in logs["val"]])
    cal_fr = [fragments(r["pair_id"]) for r in logs["val"]]
    res = {"calibration_scenes": dict(Counter(cal_sc.tolist())), "estimators": {}}
    for est, S_ in (("sc2", sel), ("turbo", sel), ("mac", sel_mac)):
        cfg = S_[est]["selected"]["mondrian"]
        A.CLASSIFIER = cfg["classifier"]
        tr, mdps = S.build(logs, est, B.LADDERS_EXT[cfg["ladder"]])
        edges = np.array(cfg["param"]["edges"])
        ref = S.full_ok(logs["val"], est)
        # 0. the certification is reproduced
        assert certify_groups(tr["val"], ref, edges) == cfg["param"]["lambdas"], est
        o_cal = S.policy_outcome(tr["val"], mdps, "mondrian", cfg["param"])
        loss = ref & ~o_cal.ok
        assert abs(loss.mean() - cfg["val_risk"]) < 1e-12, est
        gate = S.fit_gate_for(logs, D, est, cfg, (tr, mdps), "budgetc")
        out = {"config": {k: cfg[k] for k in ("ladder", "classifier", "param")}}
        # 1. calibration losses by scene, fragment and group
        gv = S.groups_of(tr["val"], edges)
        li = np.flatnonzero(loss)
        fr = Counter(f for i in li for f in cal_fr[i])
        out["cal"] = {"n": len(loss), "losses": int(loss.sum()),
                      "by_scene": dict(Counter(cal_sc[li].tolist())),
                      "scenes_with_loss": int(len(set(cal_sc[li].tolist()))),
                      "by_group": {int(g): {"n": int((gv == g).sum()), "losses": int(loss[gv == g].sum())}
                                   for g in range(G)},
                      "fragments_in_losses": len(fr), "max_losses_sharing_a_fragment": max(fr.values(), default=0),
                      "lost_pairs": [logs["val"][i]["pair_id"] for i in li],
                      "homogeneity": homogeneity(loss, cal_sc, rng)}
        # 1b. fresh blind test, gated final method: reproduced, and losses by scene
        out["blind"] = {}
        for t in BLIND:
            o = S.policy_outcome(tr[t], mdps, "mondrian", cfg["param"])
            full = A.fixed_stage([B.trajectory_ladder(r, est, (4,)) for r in logs[t]], 0)
            if gate.clf is not None:
                gated = gate.predict(S.load_gate_features(t, logs[t])[0])
                o = S.gated_outcome(o, full, gated, S.gate_eval_charges(logs[t], "budgetc", gate.kind))
            pub = S_[est]["test"][t]["mondrian"]
            assert abs(np.mean(full.ok & ~o.ok) - pub["risk"]) < 1e-12, (est, t)
            assert abs(full.s.mean() / o.s.mean() - pub["speedup"]) < 1e-9, (est, t)
            sc = np.array([r["scene"] for r in logs[t]])
            lt = full.ok & ~o.ok
            # 3a. recall difference full - CAB with scenes resampled (pairs pooled, as in the paper)
            lo, ub95, hi = cluster_boot(full.ok.astype(float) - o.ok, np.ones(len(sc)), sc, rng)
            out["blind"][t] = {"n": len(sc), "scenes": int(len(set(sc.tolist()))), "losses": int(lt.sum()),
                               "losses_by_scene": dict(Counter(sc[lt].tolist())),
                               "delta_rr": float(full.ok.mean() - o.ok.mean()),
                               "ub95_within_scene_published": pub["ub95"], "ub95_scene_bootstrap": ub95,
                               "margin": B.MARGIN[t], "non_inferior_scene_bootstrap": bool(ub95 < B.MARGIN[t]),
                               "scene_rr_full": {s: float(full.ok[sc == s].mean()) for s in np.unique(sc)}}
            # 3b. live speed-up (existing rows) with scenes resampled
            rs = [r for r in live if r["est"] == est and r["subset"] == t]
            if rs:
                ls = np.array([r["scene"] for r in rs])
                tf = np.array([r["full"]["s"] for r in rs])
                ta = np.array([r["budgetc+v3"]["s"] for r in rs])
                w = A.stratified_bootstrap(lambda i: tf[i].mean() / ta[i].mean(), ls, B=2000, seed=1)
                per = {s: float(tf[ls == s].sum() / ta[ls == s].sum()) for s in np.unique(ls)}
                c_lo, _, c_hi = cluster_boot(tf, ta, ls, rng)
                out["blind"][t]["live"] = {"n": len(rs), "speedup": float(tf.mean() / ta.mean()),
                                           "ci_within_scene": [float(np.quantile(w, 0.025)), float(np.quantile(w, 0.975))],
                                           "ci_scene_bootstrap": [c_lo, c_hi],
                                           "scenes_faster": int(sum(v > 1 for v in per.values())),
                                           "scenes": len(per), "per_scene": per}
        # 2. leave-one-scene-out recertification (ungated policy, as certified; development sets only)
        dev_full = {t: A.fixed_stage([B.trajectory_ladder(r, est, (4,)) for r in logs[t]], 0) for t in DEV}

        def dev_eval(param):
            if min(param["lambdas"]) > 1.0:  # never stops early: the full budget (select_ladder's dominance rule)
                return {t: {"speed": 1.0, "risk": 0.0} for t in DEV}
            r_ = {}
            for t in DEV:
                o = S.policy_outcome(tr[t], mdps, "mondrian", param)
                r_[t] = {"speed": float(dev_full[t].s.mean() / o.s.mean()),
                         "risk": float(np.mean(dev_full[t].ok & ~o.ok))}
            return r_

        out["loso"] = {"all": {"lambdas": cfg["param"]["lambdas"], "cal_risk": float(loss.mean()),
                               "dev": dev_eval(cfg["param"])}, "drop": {}}
        for s in np.unique(cal_sc):
            keep = cal_sc != s
            trv = [x for x, k in zip(tr["val"], keep) if k]
            lams = certify_groups(trv, ref[keep], edges)
            param = {"edges": edges.tolist(), "lambdas": lams}
            oc = S.policy_outcome(trv, mdps, "mondrian", param)
            out["loso"]["drop"][str(s)] = {"n_cal": int(keep.sum()), "lambdas": lams,
                                           "cal_risk": float(np.mean(ref[keep] & ~oc.ok)), "dev": dev_eval(param)}
        res["estimators"][est] = out
        print(est, "cal losses", out["cal"]["losses"], out["cal"]["by_scene"], out["cal"]["homogeneity"], flush=True)
    A.CLASSIFIER = "logit"
    (ROOT / "audit" / "cluster_checks.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print("written audit/cluster_checks.json")


if __name__ == "__main__":
    main()
