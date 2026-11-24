"""Generate LaTeX macros and tables for the report from results/*.csv and parameters.csv.

Every number in report/main.tex comes from a macro defined here, so the PDF is traceable to the
scripts and can be regenerated with one command. Missing results produce a visible 'pending' marker.

Run:  .\\env\\Scripts\\python.exe src\\report_numbers.py
Writes report/generated/numbers.tex, report/generated/parameters_table.tex
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "report" / "generated"
PENDING = r"\textbf{[pending]}"


def f0(x):
    return f"{x:,.0f}"


def f1(x):
    return f"{x:,.1f}"


def f2(x):
    return f"{x:.2f}"


def pct(x, d=0):
    return f"{100 * x:.{d}f}\\,\\%"


def tex_escape(s: str) -> str:
    s = str(s)
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}"),
                 ("–", "--"), ("—", "---"), (">=", r"$\geq$"), ("<=", r"$\leq$")]:
        s = s.replace(a, b)
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m = {}
    s = pd.read_csv(RES / "mc_summary.csv").set_index("system")
    for k in ("gas", "wind", "pv"):
        m[f"{k}Median"] = f0(s.loc[k, "50%"]) if k == "gas" else f1(s.loc[k, "50%"])
        m[f"{k}Lo"] = f0(s.loc[k, "2.5%"]) if k == "gas" else f1(s.loc[k, "2.5%"])
        m[f"{k}Hi"] = f0(s.loc[k, "97.5%"]) if k == "gas" else f1(s.loc[k, "97.5%"])
    m["gasOverPv"] = f0(s.loc["gas", "50%"] / s.loc["pv", "50%"])
    m["gasOverWind"] = f0(s.loc["gas", "50%"] / s.loc["wind", "50%"])
    c = pd.read_csv(RES / "mc_comparison.csv").set_index("comparison").probability
    m["pWindLtPv"] = pct(c["P(wind < pv)"], 1)
    m["pvOverWind"] = f1(c["median pv / wind ratio"])
    m["corrPvWind"] = f2(c["corr(pv, wind) from shared factors"])

    b = pd.read_csv(RES / "baseline_contributions.csv")
    tot = b.groupby("system").kg_CO2e_per_kWh.sum() * 1000
    for k in ("gas", "wind", "pv"):
        m[f"{k}Central"] = f1(tot[k])
    share = lambda sys_, proc: b[(b.system == sys_) & (b.process.str.contains(proc, regex=False))].kg_CO2e_per_kWh.sum() * 1000 / tot[sys_]  # noqa: E731
    m["gasCombShare"] = pct(share("gas", "combustion"))
    m["windSteelShare"] = pct(share("wind", "steel"))
    m["pvSteelShare"] = pct(share("pv", "steel"))
    m["pvGridShare"] = pct(share("pv", "electricity, grid, China"))

    bench = pd.read_csv(RES / "benchmark_ipcc.csv").set_index("system")
    for k in ("gas", "wind", "pv"):
        m[f"{k}IpccMedian"] = f"{bench.loc[k, 'ipcc_median']:g}"
        m[f"{k}IpccRange"] = f"{bench.loc[k, 'ipcc_min']:g}--{bench.loc[k, 'ipcc_max']:g}"
        m[f"{k}IpccRatio"] = f2(bench.loc[k, "median_ratio"])

    for t in ("gas", "wind", "pv", "pv_minus_wind"):
        d = pd.read_csv(RES / f"sobol_{t}.csv").set_index("parameter")
        key = t.replace("_minus_", "Minus")
        for p, name in [("ef_steel", "Steel"), ("steel_mount", "Mount"), ("irradiation", "Irr"),
                        ("lifetime_wind", "WindLife"), ("ef_gas_upstream", "GasUp"), ("eta_gas", "Eta")]:
            if p in d.index:
                m[f"st{key[0].upper() + key[1:]}{name}"] = f2(d.loc[p, "ST"])
        m[f"nSobolParams{key[0].upper() + key[1:]}"] = str(len(d))

    w = pd.read_csv(RES / "wind_calibration.csv")
    m["upliftMin"], m["upliftMax"] = f2(w.uplift.min()), f2(w.uplift.max())
    m["looMax"] = pct(w.loo_prediction_error.abs().max())
    m["oursOverVestas"] = pct((w.ours_materials_only_g / w.vestas_without_EoL_credit_g).mean())

    ms = pd.read_csv(RES / "sensitivity_mounting.csv").set_index("mounting_scale")
    m["pvMedianQuarterMount"] = f1(ms.loc[0.25, "pv_median"])
    m["pWindLtPvQuarterMount"] = pct(ms.loc[0.25, "P(wind < pv)"], 1)
    m["pWindLtPvHalfMount"] = pct(ms.loc[0.5, "P(wind < pv)"], 1)

    eff = pd.read_csv(ROOT / "data/processed/eurostat_it_gas_plant_efficiency.csv")
    e = eff[(eff.year >= 2015) & (eff.year <= 2024)].efficiency_gross
    m["etaMin"], m["etaMax"] = f2(e.min()), f2(e.max())
    cf = pd.read_csv(ROOT / "data/processed/eurostat_it_capacity_factors.csv")
    cw = cf[(cf.technology == "wind") & (cf.year >= 2015) & (cf.year <= 2024)].capacity_factor
    m["cfWindMin"], m["cfWindMax"] = f2(cw.min()), f2(cw.max())
    pv = pd.read_csv(ROOT / "data/processed/pvgis_it_yield.csv")
    m["nSites"] = str(len(pv))
    m["irrMin"], m["irrMax"] = f0(pv.irradiation_kWh_per_m2.min()), f0(pv.irradiation_kWh_per_m2.max())
    m["nParams"] = str(len(pd.read_csv(ROOT / "data/processed/parameters.csv")))

    xs = RES / "xai_summary.csv"
    if xs.exists():
        x = pd.read_csv(xs)
        g = x[(x.model == "gradient boosting") & (x.n_train == 1000)]
        m["xaiRhoMin"], m["xaiRhoMax"] = f2(g.spearman.min()), f2(g.spearman.max())
        m["xaiMaxErrGbm"] = f2(g.max_abs_share_error.max())
        m["xaiMaxErrAll"] = f2(x.max_abs_share_error.max())
        m["xaiTopThree"] = pct(g.top3_match.mean())
        perm = g[g.method == "permutation"]
        m["xaiPermRhoMin"] = f2(perm.spearman.min())
        gap = g[g.target == "pv_minus_wind"]
        m["xaiSteelRankMin"], m["xaiSteelRankMax"] = str(int(gap.steel_rank_method.min())), str(int(gap.steel_rank_method.max()))
        m["xaiSteelRankExact"] = str(int(gap.steel_rank_exact.iloc[0]))
    sp = RES / "surrogate_performance.csv"
    if sp.exists():
        p = pd.read_csv(sp)
        q = p[(p.target == "pv") & (p.n_train == 1000)].groupby(["model", "setting"]).rel_RMSE.mean()
        for mod, key in [("linear", "Lin"), ("random forest", "Rf"), ("gradient boosting", "Gb"), ("gaussian process", "Gp"), ("polynomial chaos (deg 2)", "Pce")]:
            m[f"sur{key}In"] = pct(q.loc[(mod, "interpolation")], 1)
            m[f"sur{key}Out"] = pct(q.loc[(mod, "extrapolation")], 1)
        r2 = p[(p.target == "pv") & (p.n_train == 1000)].groupby(["model", "setting"]).R2.mean()
        for mod, key in [("linear", "Lin"), ("random forest", "Rf"), ("gradient boosting", "Gb"), ("gaussian process", "Gp"), ("polynomial chaos (deg 2)", "Pce")]:
            m[f"sur{key}RsqIn"] = f2(r2.loc[(mod, "interpolation")])
            m[f"sur{key}RsqOut"] = f2(r2.loc[(mod, "extrapolation")])
        m["surBestRsqIn"] = f2(max(r2.loc[(mod, "interpolation")] for mod in ["linear", "random forest", "gradient boosting", "gaussian process", "polynomial chaos (deg 2)"]))
        ss = pd.read_csv(RES / "surrogate_sobol.csv")
        r = ss[(ss.target == "pv") & (ss.n_train == 1000)].groupby("model").max_abs_ST_error.mean()
        for mod, key in [("linear", "Lin"), ("random forest", "Rf"), ("gradient boosting", "Gb"), ("gaussian process", "Gp"), ("polynomial chaos (deg 2)", "Pce")]:
            m[f"sur{key}StErr"] = f2(r.loc[mod])

    # ---- cancellation rule, independent vs joint sampling
    cx = pd.read_csv(RES / "cancellation.csv")
    for p_, key in [("ef_steel", "Steel"), ("ef_aluminium", "Al"), ("ef_concrete", "Conc"), ("ef_polymer", "Pol"), ("ef_copper", "Cu")]:
        m[f"shareR{key}"] = f"{cx.set_index('parameter').loc[p_, 'sharing_factor_R']:.3f}" if key == "Steel" else f2(cx.set_index("parameter").loc[p_, "sharing_factor_R"])
    from scipy.stats import spearmanr
    okc = cx.dropna(subset=["S1_exact_diff"])
    m["linRho"] = f2(spearmanr(okc.lin_share_diff, okc.S1_exact_diff).statistic)
    m["linMaxErr"] = f2(np.max(np.abs(okc.lin_share_diff - okc.S1_exact_diff.clip(lower=0))))
    ij = pd.read_csv(RES / "independent_vs_joint.csv").set_index("sampling")
    m["sdDiffJoint"] = f1(ij.iloc[0]["sd_pv_minus_wind"])
    m["sdDiffInd"] = f1(ij.iloc[1]["sd_pv_minus_wind"])
    m["sdDiffWiden"] = pct(ij.iloc[1]["sd_pv_minus_wind"] / ij.iloc[0]["sd_pv_minus_wind"] - 1)
    m["pWindLtPvInd"] = pct(ij.iloc[1]["P(wind < PV)"], 1)

    # ---- tail sensitivity
    tl = pd.read_csv(RES / "tail_vs_mean.csv")
    g_ = tl[(tl.target == "pv_minus_wind") & (tl.parameter == "lifetime_wind")].iloc[0]
    m["tailWindLifeWhole"], m["tailWindLifeTail"] = f2(g_.ST_whole), f2(g_.ST_tail)
    m["tailRhoMin"] = f2(min(spearmanr(d_.ST_whole.fillna(0), d_.ST_tail).statistic for _, d_ in tl.groupby("target")))

    # ---- robustness table
    rb = pd.read_csv(RES / "robustness.csv")
    m["robPmin"], m["robPmax"] = pct(rb["P(wind<PV)"].min(), 1), pct(rb["P(wind<PV)"].max(), 1)
    m["robSteelDiffMax"] = f2(rb.ST_steel_diff.max())
    label = {"baseline": "Baseline", "A1 spread +/-10%": r"Single-source spread $\pm$10\,\%",
             "A1 spread +/-40%": r"Single-source spread $\pm$40\,\%", "A1 uniform +/-20%": r"Single-source uniform $\pm$20\,\%",
             "all spreads x0.5": r"All spreads $\times$0.5", "all spreads x2": r"All spreads $\times$2"}
    lines_rb = []
    for _, row in rb.iterrows():
        lines_rb.append(f"{label[row['scenario']]} & {pct(row['P(wind<PV)'], 1)} & "
                        f"{row['pv_median']:.1f} ({row['pv_p2.5']:.1f}--{row['pv_p97.5']:.1f}) & "
                        f"{row['ST_steel_wind']:.2f} / {row['ST_steel_pv']:.2f} / {row['ST_steel_diff']:.2f} " + chr(92) * 2)
    # the closing rule is written here: a \bottomrule placed after \input in the table raises 'Misplaced \noalign'
    lines_rb.append(chr(92) + "bottomrule")
    (OUT / "robustness_table.tex").write_text("\n".join(lines_rb) + "\n", encoding="utf-8")

    # ---- correlated inputs vs exact Shapley effects
    shp = RES / "shapley_summary.csv"
    if shp.exists():
        sm = pd.read_csv(shp)
        ex = pd.read_csv(RES / "shapley_exact.csv")
        mlr = pd.read_csv(RES / "shapley_ml.csv")
        tag = {"SHAP covariance (path-dependent)": "CovPath", "SHAP covariance (interventional)": "CovInt",
               "SHAP mean|phi| (path-dependent)": "AbsPath", "SHAP mean|phi| (interventional)": "AbsInt",
               "permutation importance": "Perm", "Sobol ignoring dependence": "Sobol", "linear rule (analytic)": "Lin"}
        for meth, k in tag.items():
            for rho, rk in ((0.0, "Zero"), (0.9, "Nine")):
                row = sm[(sm.method == meth) & (np.isclose(sm.rho, rho))].iloc[0]
                m[f"sh{k}Tv{rk}"] = f2(row.tv_distance)
                m[f"sh{k}Rho{rk}"] = f2(row.spearman)
                m[f"sh{k}Max{rk}"] = f2(row.max_abs_error)
                m[f"sh{k}Top{rk}"] = f2(row.top3_match)
        e0 = ex[np.isclose(ex.rho, 0)].set_index("parameter").shapley_exact
        e9 = ex[np.isclose(ex.rho, 0.9)].set_index("parameter").shapley_exact
        for p_, k in (("performance_ratio", "Pr"), ("irradiation", "Irr"), ("steel_mount", "Mount"),
                      ("lifetime_wind", "LifeW"), ("lifetime_pv", "LifePv")):
            m[f"shEx{k}Zero"], m[f"shEx{k}Nine"] = f2(e0[p_]), f2(e9[p_])
        pr = mlr[(np.isclose(mlr.rho, 0.9)) & (mlr.parameter == "performance_ratio")].groupby("method").share.mean()
        for meth, k in tag.items():
            if meth in pr.index:
                m[f"shPr{k}Nine"] = f2(pr[meth])
        m["shRsqMin"], m["shRsqMax"] = f2(mlr.surrogate_R2.min()), f2(mlr.surrogate_R2.max())
        sv = pd.read_csv(RES / "shapley_validation.csv").iloc[0]
        m["shToyErr"] = f2(sv.toy_linear_gaussian_max_abs_error)
        m["shNoise"] = f2(sv.rho09_seed_noise_max_abs)
        m["shBracket"] = f2(sv.rho0_bracket_violation)
        vr = pd.read_csv(RES / "shapley_variance.csv")
        m["shSdZero"], m["shSdNine"] = f1(vr.iloc[0].sd_diff_mc), f1(vr.iloc[-1].sd_diff_mc)

    all_keys = ["surLinIn", "surLinOut", "surRfIn", "surRfOut", "surGbIn", "surGbOut", "surGpIn", "surGpOut",
                "surLinStErr", "surRfStErr", "surGbStErr", "surGpStErr", "surPceIn", "surPceOut", "surPceStErr", "surPceRsqIn", "surPceRsqOut",
                "surLinRsqIn", "surLinRsqOut", "surRfRsqIn", "surRfRsqOut", "surGbRsqIn", "surGbRsqOut", "surGpRsqIn", "surGpRsqOut", "surBestRsqIn"]
    lines = ["% Generated by src/report_numbers.py -- do not edit by hand"]
    for k in sorted(set(m) | set(all_keys)):
        lines.append(f"\\newcommand{{\\{k}}}{{{m.get(k, PENDING)}}}")
    (OUT / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Appendix: parameter table
    t = pd.read_csv(ROOT / "data/processed/parameters.csv")
    rows = []
    for r in t.itertuples():
        if r.distribution == "empirical":
            dist = "empirical"
        elif r.distribution == "choice":
            dist = "choice (3 plants)"
        elif r.distribution == "fixed":
            dist = f"fixed {r.p1:g}"
        elif r.distribution == "uniform":
            dist = f"U({r.p1:g}, {r.p2:g})"
        elif r.distribution == "triangular":
            dist = f"T({r.p1:g}, {r.p2:g}, {r.p3:g})"
        else:
            dist = f"LN(med {r.p1:g}, SD95 {r.p2:g})"
        src = str(r.source)
        src = src if len(src) < 95 else src[:92] + "..."
        rows.append(f"\\texttt{{{tex_escape(r.name)}}} & {tex_escape(r.system)} & {tex_escape(r.unit)} & "
                    f"{tex_escape(dist)} & {tex_escape(src)} \\\\")
    # \bottomrule must come from the same file: after an \input inside longtable it raises 'Misplaced \noalign'
    (OUT / "parameters_table.tex").write_text("\n".join(rows) + "\n\\bottomrule\n", encoding="utf-8")
    print(f"wrote report/generated/numbers.tex ({len(m)} macros) and parameters_table.tex ({len(rows)} rows)")


if __name__ == "__main__":
    main()
