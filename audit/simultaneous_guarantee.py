"""Protocol v3, addendum E1 (pre-registered 2026-11-03): one guarantee for all certificates at once.

The M = 30 group-conditional certificates of the final method (5 families x 3 estimators x 2 orderings) are
re-certified at delta / M; candidates (ladder, classifier kind, group edges), calibration pairs and the fixed sequence of
thresholds are unchanged. Check first: at delta = 0.1 the procedure reproduces every published threshold. Then a single
offline evaluation on the 12 test sets (72 conditions). Only logs are used; no estimator runs.

Usage: python -I audit/simultaneous_guarantee.py  ->  audit/simultaneous_guarantee.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import select_ladder as S  # noqa: E402
from acpr import analysis as A  # noqa: E402

RB = ROOT / "results" / "budget"
TESTS = {"v3_indoor_fpfh": ["v3_blind_hi", "v3_blind_lo"],
         "v2_indoor_fpfh": ["v2_blind_hi", "v2_blind_lo", "3DMatch", "3DLoMatch"],
         "v2_kitti_fpfh": ["kitti_raw_blind", "kitti_test"],
         "v2_indoor_fcgf": ["fcgfown_3DMatch", "fcgfown_3DLoMatch"],
         "v2_kitti_fcgf": ["fcgfown_kitti_raw_blind", "fcgfown_kitti_test"]}
ESTS = ("sc2", "turbo", "mac")
ORDERS = {"compat": "budgetc", "ratio": "budget"}
M = sum(len(ESTS) * len(ORDERS) for _ in TESTS)  # 30 certificates
DELTA_FW = 0.1


def selection(fam, order, est):
    name = f"ladder_selection{'_compat' if order == 'compat' else ''}_ext_{fam}_ctlauto_gate{'_mac' if est == 'mac' else ''}.json"
    return json.loads((RB / name).read_text())[est]


def certify(logs, est, cfg, delta):
    B.DELTA = delta
    A.CLASSIFIER = cfg["classifier"]
    chosen = cfg.get("chosen") or {"ladder": cfg["ladder"], "policy": cfg["policy"]}
    out, built = S.certify_choice(logs, est, {"ladder": chosen["ladder"], "policy": chosen["policy"]})
    return out, built


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None  # one family per process (parallel runs)
    res, n_cert = {"M": M, "delta_fw": DELTA_FW, "certificates": []}, 0
    for fam, tests in TESTS.items():
        if only and fam != only:
            continue
        D = S.DATASETS[fam]
        for order, prefix in ORDERS.items():
            logs = {"train": B.load(D["train"], prefix), "val": B.load(D["val"], prefix),
                    **{t: B.load(t, prefix) for t in tests}}
            for est in ESTS:
                sel = selection(fam, order, est)
                cfg = sel["selected"]["mondrian"]
                # check: the published certificate is reproduced at delta = 0.1
                c01, _ = certify(logs, est, cfg, 0.1)
                assert c01["ladder"] == cfg["ladder"] and c01["param"] == cfg["param"], (fam, order, est, c01, cfg)
                c, built = certify(logs, est, cfg, DELTA_FW / M)
                A.CLASSIFIER = cfg["classifier"]
                gate = S.fit_gate_for(logs, D, est, c, built, prefix)
                tr, mdps = built
                row = {"family": fam, "order": order, "est": est, "ladder": c["ladder"], "fallback": c["fallback"],
                       "lambdas_published": cfg["param"]["lambdas"] if isinstance(cfg["param"], dict) else cfg["param"],
                       "lambdas": c["param"]["lambdas"] if isinstance(c["param"], dict) else c["param"],
                       "cal_risk": c["val_risk"], "tests": {}}
                for t in tests:
                    full = A.fixed_stage([B.trajectory_ladder(r, est, (4,)) for r in logs[t]], 0)
                    o = S.policy_outcome(tr[t], mdps, c["policy"], c["param"])
                    if gate.clf is not None:
                        g = gate.predict(S.load_gate_features(t, logs[t])[0])
                        o = S.gated_outcome(o, full, g, S.gate_eval_charges(logs[t], prefix, gate.kind))
                    cmp = B.paired(o, full, logs[t], B.MARGIN[t])
                    pub = sel["test"][t]["mondrian"]
                    row["tests"][t] = {"risk": float(np.mean(full.ok & ~o.ok)), "speedup": cmp["speedup"],
                                       "non_inferior": cmp["non_inferior"], "ub95": cmp["ub95"],
                                       "risk_published": pub["risk"], "speedup_published": pub["speedup"]}
                res["certificates"].append(row)
                n_cert += 1
                print(f"[{n_cert}/{M}] {fam} {order} {est}: {row['ladder']} lambdas {row['lambdas_published']} -> "
                      f"{row['lambdas']}; " + "; ".join(f"{t} {v['speedup']:.2f}x (pub {v['speedup_published']:.2f}) "
                                                       f"risk {100 * v['risk']:.2f}% NI {v['non_inferior']}"
                                                       for t, v in row["tests"].items()), flush=True)
    A.CLASSIFIER, B.DELTA = "logit", 0.1
    (ROOT / "audit" / f"simultaneous_guarantee{'_' + only if only else ''}.json").write_text(json.dumps(res, indent=1, default=float))
    print("written audit/simultaneous_guarantee.json")


if __name__ == "__main__":
    main()
