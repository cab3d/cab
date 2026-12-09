"""Markdown tables of addendum H (audit/addendum_h_*.json) -> audit/ADDENDUM_H_RESULTS.md

Usage: python -I audit/addendum_h_report.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AU = ROOT / "audit"
EST = {"sc2": "SC²-PCR", "turbo": "TurboReg", "mac": "MAC"}
TEST = {"v3_blind_hi": "fresh > 30 %", "v3_blind_lo": "fresh 10–30 %", "v4_blind_hi": "second > 30 %",
        "v4_blind_lo": "second 10–30 %", "v2_blind_hi": "held-out > 30 %", "v2_blind_lo": "held-out 10–30 %",
        "3DMatch": "3DMatch", "3DLoMatch": "3DLoMatch"}


def cell(e):
    ni = "" if e["non_inferior"] else " ‡"
    return f"{e['speedup']:.2f}× / {100 * e['risk']:.2f}{ni}"


def main():
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    L = ["# Addendum H results (pre-registered on 2026-11-14)\n",
         "Cells: offline speed-up over the full budget / realized risk (%). ‡ = not non-inferior. "
         "All configurations share the final method's ordering, ladder and calibration pairs.\n"]
    c = json.loads((AU / "addendum_h_controls.json").read_text())
    L.append("Check: the rebuilt final method reproduces the published evaluation in "
             f"{sum(len(v) for v in c['check'].values())} of {sum(len(v) for v in c['check'].values())} "
             "(family, estimator, test set) conditions.\n")
    L.append("## H1. Simple stopping rule (explained correspondences ≥ t) vs the learned controller\n")
    for key, rows in c["H1"].items():
        fam, est = key.split("/")
        tests = [t for t in rows["final method"]]
        L.append(f"### {EST[est]}, {fam}\n")
        L.append("| configuration | thresholds | " + " | ".join(TEST[t] for t in tests) + " |")
        L.append("|---|---|" + "---|" * len(tests))
        order = ["final method", "final method without gate"] + [k for k in rows if k.startswith("simple")]
        for name in order:
            r = rows[name]
            th = r.get("thresholds", "")
            th = "/".join("∞" if x is None else f"{x:g}" for x in th) if th else ""
            L.append(f"| {name} | {th} | " + " | ".join(cell(r[t]) for t in tests) + " |")
        L.append("")
    L.append("## H2. Calibration schemes on the final method's candidate (same gate), by ε\n")
    for key, rows in c["H2"].items():
        fam, est = key.split("/")
        tests = [t for t in next(iter(rows.values())) if t in TEST]
        L.append(f"### {EST[est]}, {fam}\n")
        L.append("| scheme | λ per group | " + " | ".join(f"{TEST[t]} (max group risk)" for t in tests) + " |")
        L.append("|---|---|" + "---|" * len(tests))
        for name, r in rows.items():
            lam = "/".join(f"{x:g}" for x in r["lambdas"]) if "lambdas" in r else ""
            L.append(f"| {name} | {lam} | " + " | ".join(
                f"{cell(r[t])} ({100 * r[t]['max_group_risk']:.2f})" for t in tests) + " |")
        L.append("")
    bk = AU / "addendum_h_bookkeeping.json"
    if bk.exists():
        b = json.loads(bk.read_text())
        L.append("## H3. Bookkeeping\n")
        L.append("### Exact one-sided 95 % upper bounds of the risk (Clopper–Pearson), blind tests\n")
        L.append("| row | n | lost | risk % | upper bound % |")
        L.append("|---|---|---|---|---|")
        for k, v in b["bounds"].items():
            L.append(f"| {k} | {v['n']} | {v['lost']} | {100 * v['risk']:.2f} | {100 * v['cp_upper95']:.2f} |")
        L.append("\n### MAC, realized risk per difficulty group (group 0 = hard)\n")
        L.append("| test set | group 0 | group 1 | group 2 |")
        L.append("|---|---|---|---|")
        for t, gs in b["mac_groups"].items():
            if isinstance(gs, str):
                L.append(f"| {t} | {gs} | | |")
                continue
            L.append(f"| {t} | " + " | ".join(f"{100 * g['risk']:.2f} ({g['lost']}/{g['n']})" for g in gs) + " |")
        o = b["ordering"]
        L.append(f"\n### Ordering sensitivity, validation pairs ({o['n_pairs']}; SC²-PCR success on "
                 f"{o['n_success_subset']})\n")
        L.append(f"Lowe-ratio order: {o['ratio_order_in250_mean']:.1f} true inliers among the first 250.\n")
        L.append("| m | P | true inliers in first 250 | in first 500 | SC²-PCR success at 500 % |")
        L.append("|---|---|---|---|---|")
        for k, v in o.items():
            if not k.startswith("m="):
                continue
            m, P = (x.split("=")[1] for x in k.split(","))
            L.append(f"| {m} | {P} | {v['in250_mean']:.1f} | {v['in500_mean']:.1f} | {100 * v['sc2_success500']:.1f} |")
    (AU / "ADDENDUM_H_RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
