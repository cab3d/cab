"""Protocol v3, addendum G: realized risk of the final method in each difficulty group of the v4 blind test (the units
the proposition bounds), as scripts/evidence_v3.py does for the published test sets. Compatibility order. Also checks
that the per-pair outcomes reproduce the test risk of the evaluation files.

Usage: python -I audit/addendum_g_groups.py  ->  audit/addendum_g_groups.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import evidence_v3 as EV  # noqa: E402
import select_ladder as S  # noqa: E402

FAM, TESTS = "v4_indoor_fpfh", ["v4_blind_hi", "v4_blind_lo"]
RB = ROOT / "results" / "budget"


def main():
    D = S.DATASETS[FAM]
    logs = {"train": B.load(D["train"], "budgetc"), "val": B.load(D["val"], "budgetc"),
            **{t: B.load(t, "budgetc") for t in TESTS}}
    res = {}
    for est in ("sc2", "turbo", "mac"):
        sel = json.loads((RB / f"ladder_selection_compat_ext_{FAM}_ctlauto_gate{'_mac' if est == 'mac' else ''}.json")
                         .read_text())[est]
        out = EV.outcomes(FAM, est, sel["selected"]["mondrian"], logs, TESTS)
        for t, x in out.items():
            lost = x["full"].ok & ~x["o"].ok
            ref = sel["test"][t]["mondrian"]["risk"]
            assert abs(lost.mean() - ref) < 1e-12, (est, t, lost.mean(), ref)
            res[f"{est}/{t}"] = [{"group": int(g), "n": int((x["groups"] == g).sum()),
                                  "lost": int(lost[x["groups"] == g].sum()),
                                  "risk": 100 * float(lost[x["groups"] == g].mean())} for g in np.unique(x["groups"])]
    (ROOT / "audit" / "addendum_g_groups.json").write_text(json.dumps(res, indent=1))
    over = [(k, g) for k, gs in res.items() for g in gs if g["risk"] > 1.0]
    for k, gs in res.items():
        print(f"{k:18s}", "  ".join(f"g{g['group']}: {g['lost']}/{g['n']} = {g['risk']:.2f} %" for g in gs))
    print(f"{sum(len(g) for g in res.values())} groups, {len(over)} above 1 %:", over)


if __name__ == "__main__":
    main()
