"""Protocol v3, addendum H (pre-registered in PROTOCOL.md on 2026-11-14), H1 and H2, offline from the existing logs.

H1: a simple stopping rule (explained correspondences of the stage estimate >= t) in place of the learned controller,
    certified with the same Learn-then-Test, marginal and group-conditional, without and behind the final method's gate.
H2: group-conditional (delta/3 per group, the method), group-conditional at delta per group, and marginal calibration
    of the final method's own candidate (ladder, classifier, p_now), eps in {0.25, 0.5, 1, 2} %, same gate.

Every configuration is evaluated once, offline, next to the final method, which is rebuilt from its selection file
and must reproduce the published test results exactly (checked before anything else is reported).

Usage: python -I audit/addendum_h_controls.py
Writes audit/addendum_h_controls.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import select_ladder as S  # noqa: E402
from acpr import RESULTS_ROOT  # noqa: E402
from acpr import analysis as A  # noqa: E402

FAMS = {"v3_indoor_fpfh": ["v3_blind_hi", "v3_blind_lo", "v2_blind_hi", "v2_blind_lo", "3DMatch", "3DLoMatch"],
        "v4_indoor_fpfh": ["v4_blind_hi", "v4_blind_lo"]}
T_SEQ = [np.inf, 2000, 1500, 1000, 800, 600, 500, 400, 300, 250, 200, 150, 120, 100, 80, 60, 50, 40, 30, 25, 20,
         15, 10]
EPS_GRID = [0.0025, 0.005, 0.01, 0.02]
G = 3


def sel_file(fam, est):
    return RESULTS_ROOT / "budget" / (f"ladder_selection_compat_ext_{fam}_ctlauto_gate"
                                      f"{'_mac' if est == 'mac' else ''}.json")


def count_key(key):
    # trajectory_ladder stores log1p of the counts
    return (lambda st: float(np.expm1(st["log_inl_all"]))) if key == "inliers_all" else \
        (lambda st: float(np.expm1(st["log_inl"])))


def rule_outcome(trs, value, ts):
    """Stop at the first stage whose count reaches the pair's threshold (ts: one per pair)."""
    stops = [next((st["stage"] for st in t if value(st) >= th), len(t) - 1) for t, th in zip(trs, ts)]
    return A._from_stops(trs, stops)


def certify_seq(trs_val, ref_val, groups_val, make, seq, eps, delta, n_groups):
    """Learn-then-Test per group over a fixed sequence; returns one parameter per group (None: never certified)."""
    out = []
    for g in range(n_groups):
        m = groups_val == g
        sub = [t for t, x in zip(trs_val, m) if x]
        items = [make(sub, p) for p in seq]
        idx, _ = A.ltt_select(seq, items, ref_val[m], eps, delta)
        out.append(None if idx is None else seq[idx])
    return out


def evaluate(o, full, gated, charges, recs, t, groups):
    if gated is not None:
        o = S.gated_outcome(o, full, gated, charges)
    cmp = B.paired(o, full, recs, B.MARGIN[t])
    lost = full.ok & ~o.ok
    grisk = [float(lost[groups == g].mean()) for g in range(G) if (groups == g).any()]
    return {"rr": float(o.ok.mean()), "risk": float(lost.mean()), "lost": int(lost.sum()), "n": len(recs),
            "max_group_risk": max(grisk), "speedup": cmp["speedup"], "speedup_ci": cmp["speedup_ci"],
            "ub95": cmp["ub95"], "non_inferior": cmp["non_inferior"], "gains": cmp["gains"]}


def main():
    res = {"H1": {}, "H2": {}, "check": {}}
    for fam, tests in FAMS.items():
        D = S.DATASETS[fam]
        logs = {"train": B.load(D["train"], "budgetc"), "val": B.load(D["val"], "budgetc"),
                **{t: B.load(t, "budgetc") for t in tests}}
        for est in ("sc2", "turbo", "mac"):
            pub = json.loads(sel_file(fam, est).read_text())[est]
            cfg = pub["selected"]["mondrian"]
            if cfg["ladder"] == "full":
                continue
            A.CLASSIFIER = cfg["classifier"]
            ladder = B.LADDERS_EXT[cfg["ladder"]]
            tr, mdps = S.build(logs, est, ladder)
            gate = S.fit_gate_for(logs, D, est, cfg, (tr, mdps), "budgetc")
            A.CLASSIFIER = "logit"
            edges = np.array(cfg["param"]["edges"])
            assert np.allclose(edges, S.group_edges(tr["train"], G))
            ref_val = S.full_ok(logs["val"], est)
            g_val = S.groups_of(tr["val"], edges)
            key = f"{fam}/{est}"
            ctx = {}
            for t in tests:
                full = A.fixed_stage([B.trajectory_ladder(r, est, (4,)) for r in logs[t]], 0)
                gated = gate.predict(S.load_gate_features(t, logs[t])[0]) if gate.clf is not None else None
                ch = S.gate_eval_charges(logs[t], "budgetc", gate.kind) if gate.clf is not None else None
                ctx[t] = (full, gated, ch, S.groups_of(tr[t], edges))
            # the final method, rebuilt: must reproduce the published evaluation
            for t in tests:
                full, gated, ch, gr = ctx[t]
                o = S.policy_outcome(tr[t], mdps, "mondrian", cfg["param"])
                e = evaluate(o, full, gated, ch, logs[t], t, gr)
                p = pub["test"][t]["mondrian"]
                assert abs(e["speedup"] - p["speedup"]) < 1e-9 and abs(e["risk"] - p["risk"]) < 1e-12, (key, t, e, p)
                res["check"].setdefault(key, {})[t] = "reproduced"
                res["H1"].setdefault(key, {}).setdefault("final method", {})[t] = e
                res["H2"].setdefault(key, {}).setdefault("published (group, delta/3, eps 1 %)", {})[t] = e

            # H1: simple rule, primary (inliers_all) and secondary (inliers within the stage input)
            for vk in ("inliers_all", "inliers"):
                value = count_key(vk)
                make = lambda sub, th: rule_outcome(sub, value, [th] * len(sub))  # noqa: E731
                for scheme, ng, dl in (("marginal", 1, B.DELTA), ("group", G, B.DELTA / G)):
                    gv = g_val if ng == G else np.zeros(len(g_val), int)
                    ths = certify_seq(tr["val"], ref_val, gv, make, T_SEQ, B.EPS, dl, ng)
                    ths = [np.inf if x is None else x for x in ths]
                    for gate_on in (False, True):
                        name = f"simple[{vk}] {scheme}{' + gate' if gate_on else ''}"
                        out = {"thresholds": [None if np.isinf(x) else x for x in ths]}
                        for t in tests:
                            full, gated, ch, gr = ctx[t]
                            if all(np.isinf(ths)):  # never stops early: the full budget (as certify_choice does)
                                e = evaluate(full, full, None, None, logs[t], t, gr)
                            else:
                                gt = gr if ng == G else np.zeros(len(gr), int)
                                o = rule_outcome(tr[t], value, [ths[g] for g in gt])
                                e = evaluate(o, full, gated if gate_on else None, ch if gate_on else None,
                                             logs[t], t, gr)
                            out[t] = e
                        res["H1"][key][name] = out
            # the final method's controller without the gate, for the ungated comparison
            out = {}
            for t in tests:
                full, _, _, gr = ctx[t]
                out[t] = evaluate(S.policy_outcome(tr[t], mdps, "mondrian", cfg["param"]), full, None, None,
                                  logs[t], t, gr)
            res["H1"][key]["final method without gate"] = out

            # H2: calibration schemes on the final method's own candidate and scores
            make_p = lambda sub, lam: A.threshold_policy(sub, "p_now", lam)  # noqa: E731
            for eps in EPS_GRID:
                for scheme, ng, dl in (("group delta/3", G, B.DELTA / G), ("group delta", G, B.DELTA),
                                       ("marginal", 1, B.DELTA)):
                    gv = g_val if ng == G else np.zeros(len(g_val), int)
                    lams = certify_seq(tr["val"], ref_val, gv, make_p, B.LAMBDAS_P, eps, dl, ng)
                    lams = [1.01 if x is None else x for x in lams]
                    out = {"lambdas": lams}
                    for t in tests:
                        full, gated, ch, gr = ctx[t]
                        if min(lams) > 1.0:
                            e = evaluate(full, full, None, None, logs[t], t, gr)
                        else:
                            gt = gr if ng == G else np.zeros(len(gr), int)
                            stops = [next((st["stage"] for st in tt if st["p_now"] >= lams[g]), len(tt) - 1)
                                     for tt, g in zip(tr[t], gt)]
                            e = evaluate(A._from_stops(tr[t], stops), full, gated, ch, logs[t], t, gr)
                        out[t] = e
                    if scheme == "group delta/3" and eps == 0.01:
                        assert lams == cfg["param"]["lambdas"], (key, lams, cfg["param"]["lambdas"])
                    res["H2"][key][f"{scheme}, eps {100 * eps:g} %"] = out
            print(key, "done", flush=True)
    (ROOT / "audit" / "addendum_h_controls.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
