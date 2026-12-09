"""Compare regenerated result files with the committed ones (git HEAD).

A rerun of the selection scripts rewrites results/budget/*.json. The current code also writes a few bookkeeping fields
that older runs did not record (e.g. fit_s_se, classifier, gated), so a plain `git diff` shows changes even when every
number is reproduced. This script checks that every value of the committed file is unchanged in the regenerated one
and lists the keys that were only added.

Usage: python -I scripts/compare_results.py [file ...]   (default: every modified .json file under results/)
Exit status 1 if any committed value differs or is missing.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def walk(old, new, path, out):
    if isinstance(old, dict):
        if not isinstance(new, dict):
            out["changed"].append(path)
            return
        for k, v in old.items():
            if k not in new:
                out["missing"].append(f"{path}/{k}")
            else:
                walk(v, new[k], f"{path}/{k}", out)
        out["added"].update(k for k in new if k not in old)
    elif isinstance(old, list):
        if not isinstance(new, list) or len(old) != len(new):
            out["changed"].append(path)
            return
        for i, (a, b) in enumerate(zip(old, new)):
            walk(a, b, f"{path}[{i}]", out)
    elif old != new:
        out["changed"].append(path)


def main():
    files = sys.argv[1:] or subprocess.run(
        ["git", "diff", "--name-only", "--", "results/*.json", "results/**/*.json"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    if not files:
        print("no modified result files")
        return 0
    bad = 0
    for f in files:
        rel = Path(f).resolve().relative_to(ROOT).as_posix()
        old = json.loads(subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, text=True,
                                        check=True).stdout)
        new = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        out = {"changed": [], "missing": [], "added": set()}
        walk(old, new, "", out)
        ok = not out["changed"] and not out["missing"]
        bad += not ok
        note = f"; new keys: {', '.join(sorted(out['added']))}" if out["added"] else ""
        print(f"{'same' if ok else 'DIFFERENT'}  {rel}{note}")
        for p in (out["changed"] + out["missing"])[:10]:
            print(f"    {p}")
    print(f"{len(files) - bad} of {len(files)} files reproduce every committed value")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
