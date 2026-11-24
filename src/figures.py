"""Report figures generated from results/*.csv (PNG 300 dpi + PDF in figures/).

Visual language (dataviz reference palette, light mode, print):
  systems keep fixed colours everywhere: gas = blue, wind = orange, PV = aqua, PV-minus-wind = violet;
  carbon-source categories use the categorical palette in fixed order (8 slots, never cycled);
  thin marks, recessive grid, one scale per panel, titles state the takeaway, numbers in ink colours.

Run:  .\\env\\Scripts\\python.exe src\\figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from scipy.stats import gaussian_kde  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8984", "#e4e3df"
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
COL = {"gas": PALETTE[0], "wind": PALETTE[1], "pv": PALETTE[2], "pv_minus_wind": PALETTE[6]}
LABEL = {"gas": "Natural-gas CCGT", "wind": "Onshore wind", "pv": "Utility-scale PV", "pv_minus_wind": "PV minus wind"}
SYSTEMS = ["gas", "pv", "wind"]

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "font.size": 9.5, "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "legend.frameon": False, "font.family": "DejaVu Sans",
})


def save(fig, name):
    FIG.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote", f"figures/{name}.png/.pdf")


def headline(fig, title, subtitle):
    fig.text(0.01, 1.0, title, fontsize=15, fontweight="bold", color=INK, va="bottom", ha="left")
    fig.text(0.01, 0.985, subtitle, fontsize=9.5, color=INK2, va="top", ha="left")


# ---------------------------------------------------------------- Figure 0: summary card
def fig_summary_card():
    s = pd.read_csv(RES / "mc_summary.csv").set_index("system")
    comp = pd.read_csv(RES / "mc_comparison.csv").set_index("comparison").probability
    fig = plt.figure(figsize=(10, 3.6))
    fig.patch.set_facecolor(SURFACE)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.text(0.03, 0.9, "How much CO₂ does a kilowatt-hour cost in Italy?", fontsize=17, fontweight="bold")
    ax.text(0.03, 0.81, "Life-cycle greenhouse-gas emissions, open data, 10,000 correlated Monte Carlo runs",
            fontsize=10, color=INK2)
    for i, sys_ in enumerate(SYSTEMS):
        x0 = 0.03 + i * 0.32
        ax.add_patch(FancyBboxPatch((x0, 0.18), 0.29, 0.52, boxstyle="round,pad=0.0,rounding_size=0.02",
                                    facecolor="#ffffff", edgecolor=GRID, linewidth=1, transform=ax.transAxes))
        ax.add_patch(FancyBboxPatch((x0, 0.18), 0.012, 0.52, boxstyle="square,pad=0", facecolor=COL[sys_],
                                    edgecolor="none", transform=ax.transAxes))
        ax.text(x0 + 0.03, 0.62, LABEL[sys_], fontsize=11, color=INK2, va="center")
        ax.text(x0 + 0.03, 0.47, f"{s.loc[sys_, '50%']:.0f}", fontsize=40, fontweight="bold", va="center")
        ax.text(x0 + 0.03, 0.31, "g CO₂e per kWh (median)", fontsize=9.5, color=INK2, va="center")
        ax.text(x0 + 0.03, 0.24, f"95% interval {s.loc[sys_, '2.5%']:.0f}–{s.loc[sys_, '97.5%']:.0f}",
                fontsize=9.5, color=INK2, va="center")
    ratio = s.loc["gas", "50%"] / s.loc["pv", "50%"]
    ax.text(0.03, 0.07, f"Gas emits about {ratio:.0f}× more than PV.  Wind beats PV in "
            f"{comp['P(wind < pv)']:.1%} of runs.  All medians fall inside the IPCC AR5 ranges.",
            fontsize=10, color=INK)
    save(fig, "fig0_summary_card")


# ---------------------------------------------------------------- Figure 1: raincloud on one log axis
def fig_distributions():
    mc = pd.read_csv(RES / "mc_totals.csv")
    bench = pd.read_csv(RES / "benchmark_ipcc.csv").set_index("system")
    fig, ax = plt.subplots(figsize=(10, 4.6))
    rng = np.random.default_rng(0)
    grid = np.logspace(np.log10(4), np.log10(800), 600)
    for i, s in enumerate(SYSTEMS):
        y0 = len(SYSTEMS) - 1 - i
        x = mc[s].to_numpy()
        b = bench.loc[s]
        # IPCC literature range behind everything
        ax.add_patch(plt.Rectangle((b.ipcc_min, y0 - 0.32), b.ipcc_max - b.ipcc_min, 0.64,
                                   facecolor="#efeeea", edgecolor="none", zorder=0))
        ax.plot([b.ipcc_median] * 2, [y0 - 0.32, y0 + 0.32], color=MUTED, linewidth=1.4, zorder=1)
        # cloud: density of log10(x)
        kde = gaussian_kde(np.log10(x))
        dens = kde(np.log10(grid))
        dens = dens / dens.max() * 0.42
        ax.fill_between(grid, y0, y0 + dens, color=COL[s], alpha=0.9, linewidth=0, zorder=3)
        # rain: a subsample of individual runs
        sub = rng.choice(x, 600, replace=False)
        ax.scatter(sub, y0 - 0.08 - rng.random(600) * 0.2, s=2.2, color=COL[s], alpha=0.35, linewidths=0, zorder=2)
        # median + 95% interval
        lo, med, hi = np.percentile(x, [2.5, 50, 97.5])
        ax.plot([lo, hi], [y0 - 0.03] * 2, color=INK, linewidth=1.2, zorder=4)
        ax.plot(med, y0 - 0.03, "o", color=INK, markersize=5, zorder=5)
        ax.text(hi * 1.08, y0 + 0.08, f"{med:.0f}", fontsize=16, fontweight="bold", va="center", zorder=6)
        ax.text(hi * 1.08, y0 - 0.16, f"g CO₂e/kWh  ({lo:.0f}–{hi:.0f})", fontsize=8.5, color=INK2, va="center")
    ax.set_xscale("log")
    ax.set_xlim(4, 1500)
    ax.set_xticks([5, 10, 20, 50, 100, 200, 500, 1000], ["5", "10", "20", "50", "100", "200", "500", "1000"])
    ax.set_yticks(range(len(SYSTEMS)), [LABEL[s] for s in SYSTEMS[::-1]], fontsize=11, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-0.6, len(SYSTEMS) - 0.35)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("g CO₂-equivalent per kWh delivered (log scale)")
    ax.text(5.2, -0.5, "grey band: IPCC AR5 literature range (min–max), grey line: IPCC median   •   "
            "dot and bar: this study's median and 95% interval   •   cloud and dots: 10,000 runs",
            fontsize=8, color=MUTED)
    med = mc.median()
    headline(fig, f"PV emits {med.gas / med.pv:.0f}× and wind {med.gas / med.wind:.0f}× less than gas, "
                  "and the gap is robust",
             "Life-cycle GHG intensity of electricity in Italy, joint Monte Carlo with shared background draws "
             "(N = 10,000)")
    save(fig, "fig1_distributions")


# ---------------------------------------------------------------- Figure 2: where the carbon comes from
CATEGORY = {
    "natural gas, combustion": "Natural gas burned", "natural gas supply chain (IEA)": "Gas supply chain",
    "steel, crude (worldsteel)": "Steel", "electricity, grid, China (Ember, life cycle)": "Electricity (Chinese grid)",
    "aluminium (IAI)": "Aluminium", "flat/solar glass": "Glass & glass fibre", "glass fibre": "Glass & glass fibre",
    "polymers (generic)": "Polymers", "concrete C30/37": "Concrete, copper, Si process",
    "copper cathode (ICA)": "Concrete, copper, Si process", "MG-silicon, CN": "Concrete, copper, Si process",
}
CAT_ORDER = ["Natural gas burned", "Gas supply chain", "Steel", "Electricity (Chinese grid)", "Aluminium",
             "Glass & glass fibre", "Polymers", "Concrete, copper, Si process"]
CAT_COL = dict(zip(CAT_ORDER, PALETTE))


def fig_contributions():
    df = pd.read_csv(RES / "baseline_contributions.csv")
    df["category"] = df.process.map(CATEGORY)
    assert df.category.notna().all(), df[df.category.isna()].process.unique()
    t = df.groupby(["system", "category"]).kg_CO2e_per_kWh.sum().unstack(fill_value=0)[CAT_ORDER] * 1000
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for i, s in enumerate(SYSTEMS):
        y = len(SYSTEMS) - 1 - i
        row = t.loc[s]
        total = row.sum()
        left = 0.0
        for cat in CAT_ORDER:
            share = row[cat] / total
            if share <= 0:
                continue
            ax.barh(y, share, left=left, height=0.58, color=CAT_COL[cat], edgecolor=SURFACE, linewidth=2)
            if share >= 0.07:
                txt_col = "#ffffff" if cat in ("Natural gas burned", "Steel", "Polymers", "Gas supply chain") else INK
                ax.text(left + 0.012, y, f"{share:.0%}", va="center", fontsize=9.5, fontweight="bold", color=txt_col)
            left += share
        ax.text(1.015, y, f"{total:.1f} g/kWh", va="center", fontsize=11, fontweight="bold")
    ax.set_yticks(range(len(SYSTEMS)), [LABEL[s] for s in SYSTEMS[::-1]], fontsize=11, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.grid(axis="y", visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=CAT_COL[c]) for c in CAT_ORDER]
    ax.legend(handles, CAT_ORDER, ncol=4, loc="upper left", bbox_to_anchor=(0, -0.12), fontsize=8.5)
    headline(fig, "Gas is its fuel; wind and PV are mostly steel",
             "Share of life-cycle emissions by source, central parameter values (Brightway contribution analysis)")
    save(fig, "fig2_contributions")


# ---------------------------------------------------------------- Figure 3: the cancellation finding
def fig_sobol():
    st = {t: pd.read_csv(RES / f"sobol_{t}.csv").set_index("parameter").ST for t in ("wind", "pv", "pv_minus_wind")}
    params = pd.concat(st, axis=1).fillna(0)
    params = params[params.max(axis=1) >= 0.03]
    params = params.loc[params.max(axis=1).sort_values().index]
    nice = {"ef_steel": "Steel emission factor (shared)", "steel_mount": "PV mounting steel per m²",
            "irradiation": "PV site irradiation", "lifetime_wind": "Wind plant lifetime",
            "lifetime_pv": "PV plant lifetime", "cf_wind": "Wind capacity factor",
            "performance_ratio": "PV performance ratio", "wind_model": "Wind turbine model",
            "ef_aluminium": "Aluminium emission factor (shared)", "uplift_wind": "Wind non-material burdens"}
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ys = np.arange(len(params))
    for y, (name, r) in zip(ys, params.iterrows()):
        ax.plot([min(r), max(r)], [y, y], color=GRID, linewidth=3, zorder=1, solid_capstyle="round")
        for t, off in (("wind", 0), ("pv", 0), ("pv_minus_wind", 0)):
            ax.plot(r[t], y + off, "o", color=COL[t], markersize=9, markeredgecolor=SURFACE, markeredgewidth=1.5, zorder=3)
    ax.set_yticks(ys, [nice.get(p, p) for p in params.index], fontsize=10, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-0.01, 0.5)
    ax.set_xlabel("Sobol total-order index (share of output variance the parameter is involved in)")
    ax.grid(axis="y", visible=False)
    if "ef_steel" in params.index:
        y = list(params.index).index("ef_steel")
        r = params.loc["ef_steel"]
        ax.annotate("", xy=(r.pv_minus_wind + 0.008, y - 0.18), xytext=(r.wind - 0.01, y - 0.18),
                    arrowprops=dict(arrowstyle="->", color=INK, linewidth=1.1))
        ax.text(r.wind + 0.012, y + 0.02, f"drives {r.wind:.0%} of wind's and {r.pv:.0%} of PV's variance,\n"
                f"but only {r.pv_minus_wind:.0%} of the PV–wind gap: it moves both together",
                fontsize=8.8, color=INK, va="center")
    handles = [plt.Line2D([], [], marker="o", linestyle="", color=COL[t], markersize=8) for t in ("wind", "pv", "pv_minus_wind")]
    ax.legend(handles, ["Onshore wind", "Utility-scale PV", "PV minus wind (the comparison)"], loc="lower right", fontsize=9)
    headline(fig, "A shared uncertainty cancels out when you compare technologies",
             "Sobol total-order indices with all three systems sampled jointly (N = 8,192 per matrix, "
             "estimator validated on the Ishigami function)")
    save(fig, "fig3_sobol")


# ---------------------------------------------------------------- Figure 4: surrogate stress-test
def fig_surrogates():
    perf = pd.read_csv(RES / "surrogate_performance.csv")
    sens = pd.read_csv(RES / "surrogate_sobol.csv")
    models = ["linear", "random forest", "gradient boosting", "gaussian process"]
    mcol = dict(zip(models, [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]]))
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharex=True)
    panels = [("interpolation", "Inside the training range"), ("extrapolation", "Outside the training range")]
    for ax, (setting, title) in zip(axes[:2], panels):
        g = perf[(perf.target == "pv") & (perf.setting == setting)].groupby(["model", "n_train"]).rel_RMSE.mean() * 100
        for m in models:
            s = g.loc[m]
            ax.plot(s.index, s.values, "-o", color=mcol[m], linewidth=2, markersize=6, markeredgecolor=SURFACE)
            ax.text(s.index[-1] * 1.08, s.values[-1], f"{s.values[-1]:.1f}%", va="center", fontsize=8.5, color=INK2)
        ax.set_title(title, fontsize=10.5)
        ax.set_ylabel("prediction error (relative RMSE, %)")
        ax.set_ylim(bottom=0)
    g = sens[sens.target == "pv"].groupby(["model", "n_train"]).max_abs_ST_error.mean()
    for m in models:
        s = g.loc[m]
        axes[2].plot(s.index, s.values, "-o", color=mcol[m], linewidth=2, markersize=6, markeredgecolor=SURFACE, label=m)
    axes[2].set_title("Does it get the sensitivity right?", fontsize=10.5)
    axes[2].set_ylabel("max |ST surrogate − ST exact|")
    axes[2].set_ylim(bottom=0)
    for ax in axes:
        ax.set_xscale("log")
        ax.set_xticks([100, 300, 1000], ["100", "300", "1000"])
        ax.set_xlim(80, 1500)
        ax.set_xlabel("training runs")
        ax.spines["left"].set_visible(True)
    axes[2].legend(fontsize=8.5, loc="upper right")
    headline(fig, "ML surrogates interpolate well but some break outside their training data",
             "Utility PV: four surrogates trained on 100–1000 model runs, tested against the exact model "
             "(mean of 3 repetitions)")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig4_surrogates")


# ---------------------------------------------------------------- Figure 5: explainable ML vs exact Sobol
NICE_P = {"ef_steel": "Steel factor (shared)", "steel_mount": "PV mounting steel", "irradiation": "PV irradiation",
          "lifetime_wind": "Wind lifetime", "lifetime_pv": "PV lifetime", "cf_wind": "Wind capacity factor",
          "performance_ratio": "PV performance ratio", "wind_model": "Wind turbine model",
          "uplift_wind": "Wind non-material", "ef_polymer": "Polymer factor", "cell_per_panel": "Cell area/panel",
          "ef_aluminium": "Aluminium factor", "si_per_wafer": "Silicon per wafer", "grid_cn": "Chinese grid",
          "ef_concrete": "Concrete factor", "ef_glass_fibre": "Glass-fibre factor"}
METHOD_COL = {"mean|SHAP|": PALETTE[3], "SHAP variance": PALETTE[4], "permutation": PALETTE[5]}


def fig_xai(model="gradient boosting", n=1000, top=7):
    sh = pd.read_csv(RES / "xai_shares.csv")
    sh = sh[(sh.model == model) & (sh.n_train == n)]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), sharex=True)
    for ax, t in zip(axes, ["wind", "pv", "pv_minus_wind"]):
        d = sh[sh.target == t]
        ex = d.drop_duplicates("parameter").set_index("parameter").exact_ST_share
        keep = list(ex.sort_values(ascending=False).index[:top])
        if "ef_steel" in ex.index and "ef_steel" not in keep:
            keep.append("ef_steel")
        keep = keep[::-1]
        y = np.arange(len(keep))
        ax.barh(y, ex.loc[keep], color=GRID, height=0.7, label="exact Sobol (ST share)")
        for k, (meth, col) in enumerate(METHOD_COL.items()):
            v = d[d.method == meth].set_index("parameter").share.loc[keep]
            ax.plot(v, y + (k - 1) * 0.2, "o", color=col, markersize=6.5, markeredgecolor=SURFACE,
                    markeredgewidth=1, label=meth)
        ax.set_yticks(y, [NICE_P.get(p, p) for p in keep], fontsize=9, color=INK)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.set_title(LABEL[t], fontsize=10.5)
        ax.set_xlabel("share of importance")
        if "ef_steel" in keep:
            ax.get_yticklabels()[keep.index("ef_steel")].set_fontweight("bold")
    axes[0].legend(loc="lower right", fontsize=8)
    headline(fig, "ML explanations find the right drivers, but not their true weight",
             f"Importance shares from SHAP and permutation importance ({model}, {n} training runs) vs the exact "
             "variance-based answer (Sobol total-order, normalised)")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig5_xai")


if __name__ == "__main__":
    if (RES / "xai_shares.csv").exists():
        fig_xai()
    fig_summary_card()
    fig_distributions()
    fig_contributions()
    fig_sobol()
    if (RES / "surrogate_performance.csv").exists():
        fig_surrogates()
