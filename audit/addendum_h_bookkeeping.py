"""Protocol v3, addendum H3 (pre-registered in PROTOCOL.md on 2026-11-14): bookkeeping from published evaluations.

1. Realized risk per difficulty group for MAC on every test set where its calibration cuts (compatibility order, the
   final method), as scripts/evidence_v3.py does for SC2-PCR and TurboReg.
2. Exact one-sided 95 % (Clopper-Pearson) upper bounds of the risk for every row of both blind-test tables.
3. Sensitivity of the ordering to m and P on the validation pairs (never a test pair): true inliers among the first
   250 and 500, and our SC2-PCR's success at N = 500 on 300 random validation pairs (seed 0).

Usage: python -I audit/addendum_h_bookkeeping.py
Writes audit/addendum_h_bookkeeping.json
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import beta

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import evidence_v3 as E  # noqa: E402
import select_ladder as S  # noqa: E402
from acpr import RESULTS_ROOT  # noqa: E402

RB = RESULTS_ROOT / "budget"


def cp_upper(k, n, conf=0.95):
    return 1.0 if k >= n else float(beta.ppf(conf, k + 1, n - k))


def mac_groups():
    out = {}
    for fam, tests in E.FAMS.items():
        D = S.DATASETS[fam]
        cfg = json.loads((RB / f"ladder_selection_compat_ext_{fam}_ctlauto_gate_mac.json").read_text())["mac"]
        cfg = cfg["selected"]["mondrian"]
        if cfg["ladder"] == "full":
            out[fam] = "calibration keeps the full budget"
            continue
        logs = {"train": B.load(D["train"], "budgetc"), "val": B.load(D["val"], "budgetc"),
                **{t: B.load(t, "budgetc") for t in tests}}
        for t, x in E.outcomes(fam, "mac", cfg, logs, tests).items():
            lost = x["full"].ok & ~x["o"].ok
            out[t] = [{"group": int(g), "n": int((x["groups"] == g).sum()), "lost": int(lost[x["groups"] == g].sum()),
                       "risk": float(lost[x["groups"] == g].mean())} for g in np.unique(x["groups"])]
    return out


def bounds():
    out = {}
    for fam, parts in (("v3_indoor_fpfh", ("v3_blind_hi", "v3_blind_lo")),
                       ("v4_indoor_fpfh", ("v4_blind_hi", "v4_blind_lo"))):
        for est in ("sc2", "turbo", "mac"):
            sel = json.loads((RB / f"ladder_selection_compat_ext_{fam}_ctlauto_gate"
                                    f"{'_mac' if est == 'mac' else ''}.json").read_text())[est]
            for t in parts:
                n = len(B.load(t, "budgetc"))
                k = int(round(sel["test"][t]["mondrian"]["risk"] * n))
                out[f"{t}/{est}"] = {"n": n, "lost": k, "risk": k / n, "cp_upper95": cp_upper(k, n)}
    return out


def ordering_sensitivity():
    sys.path.insert(0, str(ROOT / "scripts"))
    import live_budget as L
    from acpr.data import load_pairs
    from acpr.estimators import compat_order, sc2_pcr
    ds = L.ThreeDMatch()
    pairs = load_pairs("val")
    rng = np.random.default_rng(0)
    sub = set(rng.choice(len(pairs), min(300, len(pairs)), replace=False).tolist())
    settings = [(m, P) for m in (50, 100, 200) for P in (250, 500, 1000)]
    acc = {s: {"in250": [], "in500": [], "ok500": []} for s in settings}
    ratio_in250 = []
    for i, p in enumerate(pairs):
        rp, rf, sp, sf = ds.features_pair(p)
        Pc, Qc, _ = ds.corr(sp, sf, rp, rf)
        Pc, Qc = Pc[:4000], Qc[:4000]
        gt = np.linalg.norm(Pc @ p.transform[:3, :3].T + p.transform[:3, 3] - Qc, axis=1) < 0.1
        ratio_in250.append(int(gt[:250].sum()))
        info = ds.info(p) if i in sub else None
        for m, P in settings:
            perm, _ = compat_order(Pc, Qc, m=m, pool=P)
            acc[(m, P)]["in250"].append(int(gt[perm[:250]].sum()))
            acc[(m, P)]["in500"].append(int(gt[perm[:500]].sum()))
            if i in sub:
                T, _ = sc2_pcr(Pc[perm[:500]], Qc[perm[:500]])
                acc[(m, P)]["ok500"].append(ds.ok(p, T, info))
    return {"n_pairs": len(pairs), "n_success_subset": len(sub), "ratio_order_in250_mean": float(np.mean(ratio_in250)),
            **{f"m={m},P={P}": {"in250_mean": float(np.mean(a["in250"])), "in500_mean": float(np.mean(a["in500"])),
                                "sc2_success500": float(np.mean(a["ok500"]))} for (m, P), a in acc.items()}}


def main():
    res = {"bounds": bounds()}
    print(json.dumps(res["bounds"], indent=1), flush=True)
    res["mac_groups"] = mac_groups()
    print("mac groups done", flush=True)
    res["ordering"] = ordering_sensitivity()
    (ROOT / "audit" / "addendum_h_bookkeeping.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res["ordering"], indent=1))


if __name__ == "__main__":
    main()
