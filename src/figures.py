"""Figures for the report, generated from results/*.csv (PNG + PDF in figures/).

Style: reference palette of the dataviz method (light mode, print). Systems keep fixed colours:
gas = slot 1 (blue), wind = slot 2 (orange), PV = slot 3 (aqua). Thin marks, recessive grid, one
y-scale per panel (gas has its own panel; never a dual axis), direct labels where useful.

Run:  .\\env\\Scripts\\python.exe src\\figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
COL = {"gas": "#2a78d6", "wind": "#eb6834", "pv": "#1baf7a", "pv_minus_wind": "#6250d6"}
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
LABEL = {"gas": "Natural-gas CCGT", "wind": "Onshore wind", "pv": "Utility PV", "pv_minus_wind": "PV minus wind"}

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 9, "axes.titlesize": 10,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False,
    "axes.axisbelow": True,
})


def save(fig, name):
    FIG.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", f"figures/{name}.png/.pdf")


def fig_distributions():
    mc = pd.read_csv(RES / "mc_totals.csv")
    fig, axes = plt.subplots(1, 2, figsize=(8, 3), gridspec_kw={"width_ratios": [1, 1.4]})
    panels = [(axes[0], ["gas"], "a  Natural-gas CCGT"), (axes[1], ["wind", "pv"], "b  Wind and PV (same scale)")]
    for ax, systems, title in panels:
        for s in systems:
            x = mc[s].to_numpy()
            med = np.median(x)
            lo, hi = np.percentile(x, [2.5, 97.5])
            counts, _, _ = ax.hist(x, bins=60, color=COL[s], alpha=0.85, edgecolor=SURFACE, linewidth=0.3,
                                   label=f"{LABEL[s]}: median {med:.0f}, 95% interval {lo:.0f}-{hi:.0f}")
            ax.vlines(med, 0, counts.max() * 1.05, color=INK, linewidth=0.8)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.35)  # headroom so the legend never sits on the bars
        ax.legend(loc="upper right", fontsize=7.5)
        ax.set_title(title)
        ax.set_xlabel("g CO2-eq per kWh")
        ax.set_yticks([])
        ax.grid(axis="y", visible=False)
    fig.suptitle("Life-cycle GHG intensity, Italy: Monte Carlo (N = 10,000, shared background draws)",
                 x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    save(fig, "fig1_distributions")


def fig_contributions():
    df = pd.read_csv(RES / "baseline_contributions.csv")
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))
    for ax, s in zip(axes, ["gas", "wind", "pv"]):
        d = df[df.system == s].copy()
        d["g"] = d.kg_CO2e_per_kWh * 1000
        d = d.groupby("process", as_index=False).g.sum().sort_values("g")
        ax.barh(d.process, d.g, color=COL[s], height=0.6)
        tot = d.g.sum()
        for y, v in enumerate(d.g):
            ax.text(v, y, f" {v:.1f} ({v / tot:.0%})", va="center", fontsize=7, color=INK2)
        ax.set_title(f"{LABEL[s]}: {tot:.1f} g/kWh")
        ax.set_xlim(0, d.g.max() * 1.45)
        ax.set_xlabel("g CO2-eq per kWh")
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", labelsize=7)
    fig.suptitle("Baseline contributions by background process (Brightway, central parameter values)",
                 x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    save(fig, "fig2_contributions")


def fig_sobol(top=8):
    targets = ["wind", "pv", "pv_minus_wind"]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharex=True)
    for ax, t in zip(axes, targets):
        d = pd.read_csv(RES / f"sobol_{t}.csv").head(top).iloc[::-1]
        y = np.arange(len(d))
        ax.barh(y, d.ST, color=COL[t], height=0.55, label="total order (ST)")
        ax.errorbar(d.ST, y, xerr=[d.ST - d.ST_lo, d.ST_hi - d.ST], fmt="none", ecolor=INK, elinewidth=0.7, capsize=0)
        ax.plot(d.S1.clip(lower=0), y, "o", color=INK, markersize=3.5, label="first order (S1)")
        ax.set_yticks(y, d.parameter, fontsize=7)
        ax.set_title(LABEL[t])
        ax.set_xlim(0, 1)
        ax.set_xlabel("Sobol index")
        ax.grid(axis="y", visible=False)
    axes[0].legend(loc="lower right", fontsize=7)
    fig.suptitle("What drives the uncertainty: Sobol indices (bars = total order with 95% bootstrap CI; dots = first order)",
                 x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    save(fig, "fig3_sobol")


def fig_surrogates():
    perf = pd.read_csv(RES / "surrogate_performance.csv")
    sens = pd.read_csv(RES / "surrogate_sobol.csv")
    models = ["linear", "random forest", "gradient boosting", "gaussian process"]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))
    for ax, setting in zip(axes[:2], ["interpolation", "extrapolation"]):
        g = perf[(perf.target == "pv") & (perf.setting == setting)].groupby(["model", "n_train"]).rel_RMSE.mean()
        for c, m in zip(SERIES, models):
            s = g.loc[m]
            ax.plot(s.index, s.values * 100, "-o", color=c, linewidth=2, markersize=4, label=m)
        ax.set_xscale("log")
        ax.set_xticks([100, 300, 1000], ["100", "300", "1000"])
        ax.set_xlabel("training runs")
        ax.set_ylabel("relative RMSE (%)")
        ax.set_title(f"PV: {setting}")
        ax.set_ylim(bottom=0)
    g = sens[sens.target == "pv"].groupby(["model", "n_train"]).max_abs_ST_error.mean()
    for c, m in zip(SERIES, models):
        s = g.loc[m]
        axes[2].plot(s.index, s.values, "-o", color=c, linewidth=2, markersize=4, label=m)
    axes[2].set_xscale("log")
    axes[2].set_xticks([100, 300, 1000], ["100", "300", "1000"])
    axes[2].set_xlabel("training runs")
    axes[2].set_ylabel("max |ST surrogate - ST exact|")
    axes[2].set_title("PV: sensitivity fidelity")
    axes[2].set_ylim(bottom=0)
    axes[0].legend(fontsize=7)
    fig.suptitle("Surrogate stress-test (mean of 3 repetitions)", x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    save(fig, "fig4_surrogates")


if __name__ == "__main__":
    fig_distributions()
    fig_contributions()
    fig_sobol()
    if (RES / "surrogate_performance.csv").exists():
        fig_surrogates()
