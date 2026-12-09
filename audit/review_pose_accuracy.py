"""Mock review (2026-11-14), question 5: pose accuracy of CAB against the full budget on the fresh blind test
(protocol v3, > 30 % overlap), on pairs both register. Replays the selected controllers offline
(live_budget.Controller.offline_stop) on the existing per-pair logs; no estimator is run and no new pair is used.

Usage: python -I audit/review_pose_accuracy.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_budget as B  # noqa: E402
import live_budget as L  # noqa: E402

FAMILY, SUBSET = "v3_indoor_fpfh", "v3_blind_hi"
BUDGETS = (250, 500, 1000, 2000, 4000)
out = {}
for est in ("sc2", "turbo", "mac"):
    ctrl = L.Controller("budgetc+v3", est, "extended", L.make_dataset(FAMILY))
    recs = B.load(SUBSET, "budgetc")
    rows = []
    for r in recs:
        st = ctrl.offline_stop(r, SUBSET)
        stages = {s["budget"]: s for s in r[est] if s}
        full = stages[max(stages)]
        b = BUDGETS[ctrl.ladder[st]] if st >= 0 else max(stages)  # the ladder holds indices into BUDGETS
        cab = stages[b]
        rows.append((st, full["ok15"], cab["ok15"], full["rre"], full["rte"], cab["rre"], cab["rte"],
                     b < max(stages)))
    a = np.array(rows, dtype=float)
    both = (a[:, 1] == 1) & (a[:, 2] == 1)
    early = both & (a[:, 7] == 1)
    out[est] = {
        "ladder": [BUDGETS[i] for i in ctrl.ladder], "n": len(rows), "both_registered": int(both.sum()),
        "stopped_early_and_both": int(early.sum()),
        "all_both": {"full_rre_med": float(np.median(a[both, 3])), "cab_rre_med": float(np.median(a[both, 5])),
                     "full_rte_cm_med": float(100 * np.median(a[both, 4])), "cab_rte_cm_med": float(100 * np.median(a[both, 6]))},
        "early_both": {"full_rre_med": float(np.median(a[early, 3])), "cab_rre_med": float(np.median(a[early, 5])),
                       "full_rte_cm_med": float(100 * np.median(a[early, 4])), "cab_rte_cm_med": float(100 * np.median(a[early, 6]))},
        "lost": int(((a[:, 1] == 1) & (a[:, 2] == 0)).sum()), "gained": int(((a[:, 1] == 0) & (a[:, 2] == 1)).sum()),
    }
    print(est, json.dumps(out[est]))
(ROOT / "audit" / "review_pose_accuracy.json").write_text(json.dumps(out, indent=1))
