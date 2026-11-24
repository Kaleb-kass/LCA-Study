"""Add the polynomial-chaos surrogate to the surrogate stress-test (same protocol, seeds and training sets as
src/surrogates.py), appending its rows to results/surrogate_performance.csv and results/surrogate_sobol.csv.

Run:  .\\env\\Scripts\\python.exe src\\surrogates_pce.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis  # noqa: E402
import params  # noqa: E402
import sobol  # noqa: E402
import surrogates as S  # noqa: E402
from pce import PCE2  # noqa: E402

RESULTS = S.RESULTS
NAME = "polynomial chaos (deg 2)"


def main() -> None:
    perf, sens = [], []
    for tname, target in S.TARGETS.items():
        names = analysis.influential(target, params.uncertain_names())
        d = len(names)
        f = lambda u: analysis.evaluate(target, u, names) * 1000  # noqa: E731
        rng = np.random.default_rng(7)
        u_in = rng.random((S.N_TEST, d))
        y_in = f(u_in)
        u_out = rng.random((S.N_TEST * 4, d))
        u_out = u_out[np.any((u_out < S.BOX[0]) | (u_out > S.BOX[1]), axis=1)][:S.N_TEST]
        y_out = f(u_out)
        a, b, ab = sobol.saltelli_matrices(S.N_SOBOL, d, np.random.default_rng(11))
        exact = sobol.indices(f(a), f(b), np.array([f(ab[i]) for i in range(d)]), n_boot=1)["ST"]
        for n in S.N_TRAIN:
            for rep in range(S.REPS):
                r = np.random.default_rng(1000 * n + rep)
                u_tr = r.random((n, d))
                u_box = S.BOX[0] + (S.BOX[1] - S.BOX[0]) * r.random((n, d))
                m_full, m_box = PCE2().fit(u_tr, f(u_tr)), PCE2().fit(u_box, f(u_box))
                perf.append({"target": tname, "model": NAME, "n_train": n, "rep": rep, "setting": "interpolation",
                             **S.metrics(y_in, m_full.predict(u_in))})
                perf.append({"target": tname, "model": NAME, "n_train": n, "rep": rep, "setting": "extrapolation",
                             **S.metrics(y_out, m_box.predict(u_out))})
                _, st = m_full.sobol_analytic()
                g = m_full.predict
                st_mc = sobol.indices(g(a), g(b), np.array([g(ab[i]) for i in range(d)]), n_boot=1)["ST"]
                sens.append({"target": tname, "model": NAME, "n_train": n, "rep": rep,
                             "max_abs_ST_error": float(np.max(np.abs(st - exact))),
                             "spearman_ST": float(spearmanr(st, exact).statistic),
                             "top3_match": len(set(np.argsort(-exact)[:3]) & set(np.argsort(-st)[:3])) / 3})
                print(f"{tname:14s} n={n:5d} rep={rep}  R2_in={perf[-2]['R2']:.3f} R2_out={perf[-1]['R2']:.3f} "
                      f"ST_err={sens[-1]['max_abs_ST_error']:.3f}  (analytic vs sampled ST differ by "
                      f"{np.max(np.abs(st - st_mc)):.3f})")
    for fname, new in (("surrogate_performance.csv", perf), ("surrogate_sobol.csv", sens)):
        old = pd.read_csv(RESULTS / fname)
        old = old[old.model != NAME]
        pd.concat([old, pd.DataFrame(new)]).to_csv(RESULTS / fname, index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
