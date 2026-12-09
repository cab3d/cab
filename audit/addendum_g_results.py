"""Protocol v3, addendum G: results of the final method with fresh calibration on the fresh v4 blind test, laid out as
Table 1 of the paper (recall, loss [one-sided 95 % bound], non-inferiority, live and offline speed-up, operation
reduction, risk), next to protocol v3's fresh blind test. Compatibility order = the method; ratio order reported
offline. Also checks the live files for stalls (a run longer than 10x the median full-budget time, as
scripts/retime_stalls.py) and that live and offline stopping decisions agree.

Usage: python -I audit/addendum_g_results.py  ->  audit/addendum_g_results.json
"""
import json
from pathlib import Path

import numpy as np

from acpr import analysis as A

ROOT = Path(__file__).resolve().parents[1]
RB = ROOT / "results" / "budget"
ESTS = {"sc2": "SC2-PCR", "turbo": "TurboReg", "mac": "MAC"}
PARTS = {"v4": ("v4_blind_hi", "v4_blind_lo"), "v3": ("v3_blind_hi", "v3_blind_lo")}


def sel_file(fam, order, est):
    return RB / (f"ladder_selection{'_compat' if order == 'compat' else ''}_ext_{fam}_ctlauto_gate"
                 f"{'_mac' if est == 'mac' else ''}.json")


def live_file(fam, est):
    return RB / f"live_budget_compare_ext_{fam}_v3{'_mac' if est == 'mac' else ''}.json"


def offline(fam, order, est, subset):
    s = json.loads(sel_file(fam, order, est).read_text())[est]
    t, full = s["test"][subset]["mondrian"], s["test"][subset]["full"]
    m = s["selected"]["mondrian"]
    return {"n": None, "rr_full": 100 * full["rr"], "rr": 100 * t["rr"], "loss": 100 * t["delta_rr"],
            "ub": 100 * t["ub95"], "ni": t["non_inferior"], "speed_offline": t["speedup"], "ops": t["ops_ratio"],
            "risk": 100 * t["risk"], "losses": t["losses"], "gains": t["gains"], "gated": t.get("gated"),
            "ladder": m["ladder"], "classifier": m["classifier"], "gate": m["gate"].get("kind"),
            "lambda": m["param"], "cal_risk": 100 * m["val_risk"]}


def live(fam, est, subset):
    rows = [r for r in json.loads(live_file(fam, est).read_text()) if r["est"] == est and r["subset"] == subset]
    sc = np.array([r["scene"] for r in rows])
    tf = np.array([r["full"]["s"] for r in rows])
    ta = np.array([r["budgetc+v3"]["s"] for r in rows])
    sp = A.stratified_bootstrap(lambda i: tf[i].mean() / ta[i].mean(), sc, B=2000, seed=1)
    med = np.median(tf)
    stalls = int(sum(max(r[j]["s"] for j in r["run_order"]) > 10 * med for r in rows))
    return {"n_live": len(rows), "speed_live": tf.mean() / ta.mean(),
            "speed_live_ci": [float(np.quantile(sp, .025)), float(np.quantile(sp, .975))],
            "full_ms": 1e3 * tf.mean(), "cab_ms": 1e3 * ta.mean(), "stalls": stalls,
            "agree": 100 * float(np.mean([r["budgetc+v3"]["stop"] == r["budgetc+v3"]["offline_stop"] for r in rows])),
            "live_rr_full": 100 * float(np.mean([r["full"]["ok"] for r in rows])),
            "live_rr_cab": 100 * float(np.mean([r["budgetc+v3"]["ok"] for r in rows]))}


def main():
    res = {}
    for tag, fam in (("v4", "v4_indoor_fpfh"), ("v3", "v3_indoor_fpfh")):
        for est in ESTS:
            for part, subset in zip(("hi", "lo"), PARTS[tag]):
                k = f"{tag}/{est}/{part}"
                res[k] = {"compat": offline(fam, "compat", est, subset), "ratio": offline(fam, "ratio", est, subset)}
                res[k]["compat"].update(live(fam, est, subset))
    (ROOT / "audit" / "addendum_g_results.json").write_text(json.dumps(res, indent=1))
    print(f"{'':16s} {'RR full':>7s} {'RR CAB':>6s} {'loss [UB]':>13s} NI  {'live':>18s} {'offl':>5s} {'ops':>5s} "
          f"{'risk':>5s} | ratio order: NI risk offl | stalls agree")
    for k, v in res.items():
        c, r = v["compat"], v["ratio"]
        print(f"{k:16s} {c['rr_full']:7.1f} {c['rr']:6.1f} {c['loss']:5.2f} [{c['ub']:5.2f}] {'y' if c['ni'] else 'N'}  "
              f"{c['speed_live']:.2f} [{c['speed_live_ci'][0]:.2f},{c['speed_live_ci'][1]:.2f}] {c['speed_offline']:5.2f} "
              f"{c['ops']:5.2f} {c['risk']:5.2f} | {'y' if r['ni'] else 'N'} {r['risk']:5.2f} {r['speed_offline']:5.2f} | "
              f"{c['stalls']} {c['agree']:.0f}%")
    for k, v in res.items():
        if k.startswith("v4") and k.endswith("hi"):
            c = v["compat"]
            print(k, "ladder", c["ladder"], "classifier", c["classifier"], "gate", c["gate"], "lambda", c["lambda"],
                  f"cal risk {c['cal_risk']:.2f} %")


if __name__ == "__main__":
    main()
