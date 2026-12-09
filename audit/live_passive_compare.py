"""Protocol v3, addendum F: the passive-wait live timing next to the published live runs (same pairs, same harness).
Per estimator and test part: mean times, speed-up over the full budget (scene-stratified bootstrap interval, as in
scripts/live_budget.py), the gate's paired cost (final method minus CAB without the gate, ms per pair), and agreement
of live and offline stopping decisions. Checks that both runs timed the same pairs.

Usage: python -I audit/live_passive_compare.py  ->  audit/live_passive_compare.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from acpr import analysis as A  # noqa: E402

PUB = {"sc2": "live_budget_compare_ext_v3_indoor_fpfh_v3.json", "turbo": "live_budget_compare_ext_v3_indoor_fpfh_v3.json",
       "mac": "live_budget_compare_ext_v3_indoor_fpfh_v3_mac.json"}
GATE = {"budgetc+v3": "budgetc", "budget+v3": "budget"}


def stats(rs, prefixes):
    sc = np.array([r["scene"] for r in rs])
    tb = np.array([r["full"]["s"] for r in rs])
    out = {"n": len(rs), "full_ms": 1e3 * tb.mean(), "full_rr": float(np.mean([r["full"]["ok"] for r in rs]))}
    for pf in prefixes:
        ta = np.array([r[pf]["s"] for r in rs])
        sp = A.stratified_bootstrap(lambda i: tb[i].mean() / ta[i].mean(), sc, B=2000, seed=1)
        d = {"ms": 1e3 * ta.mean(), "speedup": tb.mean() / ta.mean(),
             "ci": [float(np.quantile(sp, .025)), float(np.quantile(sp, .975))],
             "rr": float(np.mean([r[pf]["ok"] for r in rs])),
             "agree": float(np.mean([r[pf]["stop"] == r[pf]["offline_stop"] for r in rs]))}
        if pf in GATE and GATE[pf] in prefixes:
            diff = 1e3 * (ta - np.array([r[GATE[pf]]["s"] for r in rs]))
            bs = A.stratified_bootstrap(lambda i: diff[i].mean(), sc, B=2000, seed=1)
            d["gate_cost_ms"] = float(diff.mean())
            d["gate_cost_ci"] = [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]
        out[pf] = d
    return out


def main():
    res = {}
    for est, f in PUB.items():
        pas = json.loads((ROOT / "audit" / f"live_passive_{est}.json").read_text())
        pub = [r for r in json.loads((ROOT / "results" / "budget" / f).read_text()) if r["est"] == est]
        prefixes = [p for p in pas[0]["run_order"] if p != "full"]
        for subset in ("v3_blind_hi", "v3_blind_lo"):
            a = [r for r in pas if r["subset"] == subset]
            b = [r for r in pub if r["subset"] == subset]
            assert [r["pair_id"] for r in a] == [r["pair_id"] for r in b], (est, subset, "different pairs")
            res[f"{est}/{subset}"] = {"passive": stats(a, prefixes), "published": stats(b, prefixes)}
    (ROOT / "audit" / "live_passive_compare.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        for pf in ("budgetc", "budgetc+v3"):
            p, q = v["passive"][pf], v["published"][pf]
            g = (f" gate {q.get('gate_cost_ms', float('nan')):+.1f} -> {p.get('gate_cost_ms', float('nan')):+.1f} ms"
                 if "gate_cost_ms" in p else "")
            print(f"{k:18s} {pf:11s} published {q['speedup']:.2f}x [{q['ci'][0]:.2f}, {q['ci'][1]:.2f}]  passive "
                  f"{p['speedup']:.2f}x [{p['ci'][0]:.2f}, {p['ci'][1]:.2f}]  agree {100 * p['agree']:.0f}%{g}")


if __name__ == "__main__":
    main()
