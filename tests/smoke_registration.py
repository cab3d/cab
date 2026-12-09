"""Run a CPU smoke test with synthetic correspondences and no external inputs."""
import numpy as np
from scipy.spatial.transform import Rotation

from acpr.analysis import Outcome, ltt_select
from acpr.estimators import compat_order, sc2_pcr, turboreg
from acpr.gate import FEATURES, fit_gate, signals
from acpr.mac import mac
from acpr.metrics import rre_rte


def main():
    rng = np.random.default_rng(42)
    xyz = rng.uniform(-2, 2, size=(128, 3))
    truth = np.eye(4)
    truth[:3, :3] = Rotation.from_rotvec([0.27, -0.15, 0.39]).as_matrix()
    truth[:3, 3] = [0.61, -0.43, 0.35]
    target = xyz @ truth[:3, :3].T + truth[:3, 3]
    outliers = rng.choice(len(xyz), size=40, replace=False)
    target[outliers] = rng.uniform(-4, 4, size=(len(outliers), 3))
    index, ops = compat_order(xyz, target, m=30, pool=96, thr=0.10)
    features, reused = signals(xyz, target, np.linspace(0.1, 0.99, len(xyz)),
                               thr=0.10, m=30, pool=96, return_order=True)
    assert ops > 0 and np.array_equal(np.sort(index), np.arange(len(xyz)))
    assert np.array_equal(index, reused) and set(features) == set(FEATURES)
    assert np.isfinite(list(features.values())).all()
    prefix = index[:48]
    assert not np.isin(prefix, outliers).any(), "expected an all-inlier prefix"
    print(f"Ranked {len(xyz)} correspondences with {len(outliers)} outliers. The top {len(prefix)} are inliers.")
    for name, estimator in [('SC2-PCR', sc2_pcr), ('TurboReg', turboreg), ('MAC', mac)]:
        estimate, stats = estimator(xyz[prefix], target[prefix])
        re, te = rre_rte(truth, estimate)
        assert stats['inliers'] == len(prefix) and re < 1e-4 and te < 1e-8, (name, re, te)
        print(f"{name} recovered the pose. Rotation error {re:.3g} deg, translation error {te:.3g} m.")
    # Two deliberately separable cost regimes exercise gate fitting and inference.
    X = np.tile(np.array([[-1.0], [1.0]]), (30, 1))
    costs = np.where(X[:, 0] > 0, 8.0, 1.0)
    gate = fit_gate(X, costs, np.full(len(X), 4.0), np.full(len(X), 0.1), kinds=('logit',))
    assert np.array_equal(gate.predict([[-1.0], [1.0]]), [False, True])
    # A fixed sequence should certify the conservative policy and reject the next one.
    ref = np.ones(500, dtype=bool)
    zeros = np.zeros(len(ref))
    loose = ref.copy()
    loose[:15] = False
    def outcome(ok):
        return Outcome(ok=ok, ok15=ok.copy(), ce=zeros, s=zeros, stop=zeros.astype(int))
    chosen, pvals = ltt_select([0, 1], [outcome(ref), outcome(loose)], ref, eps=0.01, delta=0.1)
    assert chosen == 0 and len(pvals) == 2 and pvals[0] <= 0.1 < pvals[1]
    print("Gate routes both synthetic regimes correctly. Learn-then-Test selects only the conservative policy.")


if __name__ == "__main__":
    main()
