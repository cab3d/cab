"""Protocol v3, addendum G, amendment 1 (PROTOCOL.md): fitting and calibration from disjoint scenes.

The split of protocol v4 draws its calibration pairs (never processed) and its fitting pairs (already logged) from the
same 40 pool scenes. Here those 40 scenes are permuted with numpy.random.default_rng(20261104) and assigned to
calibration until their v4 calibration pairs number at least 3,000 (the calibration size of protocol v2); the other
scenes are fitting scenes. Calibration v4g_cal: the v4_cal pairs of the calibration scenes; fitting v4g_fit: the v4_fit
pairs of the fitting scenes, whose existing log records are copied (renamed, same computation). The blind test
(v4_blind_hi, v4_blind_lo) is unchanged. Uses only metadata and log identities, never an outcome; re-running
reproduces the same files.

Usage: python -I scripts/make_splits_g.py
"""
import json
from collections import Counter

import numpy as np

from acpr import LOG_ROOT, RESULTS_ROOT
from acpr.data import THREEDMATCH_ROOT

SEED, TARGET = 20261104, 3000


def main():
    meta = THREEDMATCH_ROOT / "metadata"
    fit = json.loads((meta / "v4_fit.json").read_text())
    cal = json.loads((meta / "v4_cal.json").read_text())
    nc = Counter(x["scene"] for x in cal)
    scenes = sorted({x["scene"] for x in fit} | set(nc))
    perm = [scenes[i] for i in np.random.default_rng(SEED).permutation(len(scenes))]
    cal_scenes, n = [], 0
    for s in perm:
        if n >= TARGET:
            break
        cal_scenes.append(s)
        n += nc[s]
    cal_set = set(cal_scenes)
    g_cal = [x for x in cal if x["scene"] in cal_set]
    g_fit = [x for x in fit if x["scene"] not in cal_set]
    (meta / "v4g_cal.json").write_text(json.dumps(g_cal))
    (meta / "v4g_fit.json").write_text(json.dumps(g_fit))
    keep = {f"v4_fit/{x['scene']}/{x['frag0']}_{x['frag1']}" for x in g_fit}
    copied = {}
    for prefix in ("budget", "budgetc"):
        out = []
        for line in open(LOG_ROOT / f"{prefix}_v4_fit.jsonl"):
            if not line.strip():
                continue
            r = json.loads(line)
            if r["pair_id"] in keep:
                out.append(json.dumps({**r, "pair_id": "v4g_fit/" + r["pair_id"].split("/", 1)[1], "subset": "v4g_fit"}))
        (LOG_ROOT / f"{prefix}_v4g_fit.jsonl").write_text("\n".join(out) + "\n")
        copied[prefix] = len(out)
    assert copied["budget"] == copied["budgetc"] == len(g_fit), copied
    res = {"seed": SEED, "target": TARGET, "cal_scenes": cal_scenes, "fit_scenes": sorted(set(scenes) - cal_set),
           "pairs": {"v4g_fit": len(g_fit), "v4g_cal": len(g_cal)}, "log_records_copied": copied}
    out = RESULTS_ROOT / "protocol_v4" / "addendum_g_split.json"
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res["pairs"]), len(cal_scenes), "calibration scenes,", len(res["fit_scenes"]), "fitting scenes")


if __name__ == "__main__":
    main()
