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
    models = ["linear", "polynomial chaos (deg 2)", "random forest", "gradient boosting", "gaussian process"]
    mcol = dict(zip(models, [PALETTE[0], PALETTE[6], PALETTE[1], PALETTE[2], PALETTE[3]]))
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharex=True)
    panels = [("interpolation", "Inside the training range"), ("extrapolation", "Outside the training range")]
    for ax, (setting, title) in zip(axes[:2], panels):
        g = perf[(perf.target == "pv") & (perf.setting == setting)].groupby(["model", "n_train"]).rel_RMSE.mean() * 100
        ends = []
        for m in models:
            s = g.loc[m]
            ax.plot(s.index, s.values, "-o", color=mcol[m], linewidth=2, markersize=6, markeredgecolor=SURFACE)
            ends.append([s.values[-1], f"{s.values[-1]:.1f}%", mcol[m]])
        ends.sort(key=lambda e: e[0])
        ypos = [e[0] for e in ends]
        for k in range(1, len(ypos)):  # keep end labels at least 0.9 percentage points apart
            ypos[k] = max(ypos[k], ypos[k - 1] + 0.9)
        for (v, txt, col), yp in zip(ends, ypos):
            ax.text(1000 * 1.1, yp, txt, va="center", fontsize=8.5, color=INK2)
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
    headline(fig, "Tree and kernel surrogates lose the most outside their training range; linear and polynomial barely change",
             "Utility PV: five surrogates trained on 100–1000 model runs, tested against the exact model "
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


# ---------------------------------------------------------------- Methodology flowchart
def fig_flowchart():
    from matplotlib.patches import FancyArrowPatch

    n_params = len(pd.read_csv(ROOT / "data/processed/parameters.csv"))
    n_sites = len(pd.read_csv(ROOT / "data/processed/pvgis_it_yield.csv"))
    n_mc = len(pd.read_csv(RES / "mc_totals.csv"))
    loo = pd.read_csv(RES / "wind_calibration.csv").loo_prediction_error.abs().max()
    stages = [
        ("1  Open data", PALETTE[0], "#ffffff", [
            ("PV inventories", "IEA PVPS 2020, silicon chain\nto panel, mounting, inverter"),
            ("Wind materials", "3 public Vestas LCAs\n(ISO-reviewed)"),
            ("Italian conditions", f"Eurostat, ISPRA,\nPVGIS ({n_sites} sites)"),
            ("Background factors", "worldsteel, IAI, ICA,\nEmber, IEA, EPDs"),
        ], "licence checked\nbefore every download"),
        ("2  Processing", PALETTE[3], INK, [
            ("Fetch scripts", "raw files + manifest\n(URL, date, SHA-256, licence)"),
            ("Harmonisation", "units, mid-year capacity,\nper-kWh scaling"),
            ("Parameter table", f"{n_params} parameters, each with\na distribution and a source"),
        ], None),
        ("3  Models", PALETTE[2], "#ffffff", [
            ("One equation each", "gas CCGT · onshore wind ·\nutility PV, 1 kWh to grid"),
            ("Brightway", "baseline + contribution\nanalysis, GWP100 (AR6)"),
            ("NumPy twin", "vectorised for\n100,000s of runs"),
        ], "Brightway = NumPy\nto machine precision"),
        ("4  Uncertainty", PALETTE[1], "#ffffff", [
            ("Wind calibration", "non-material burdens\nfrom Vestas LCAs"),
            ("Joint Monte Carlo", f"{n_mc:,} runs, background\nshared by all systems"),
            ("Sobol indices", "each system and the\nPV − wind difference"),
            ("What-if", "lighter PV mounting\nstructure"),
        ], f"Ishigami · wind LOO ≤{loo:.0%}\nIPCC AR5 benchmark"),
        ("5  Machine learning", PALETTE[6], "#ffffff", [
            ("Surrogate stress-test", "4 models, inside vs outside\nthe training range"),
            ("Explainable ML", "SHAP + permutation\nvs exact Sobol indices"),
        ], "exact model = ground truth"),
        ("6  Outputs", PALETTE[5], "#ffffff", [
            ("Results", "tables in results/"),
            ("Figures", "report figures +\ninteractive explorer"),
            ("Report", "LaTeX PDF, every number\ngenerated from results"),
        ], None),
    ]
    # wide, one row (portfolio / explorer) and compact, two rows of three (report page width)
    _draw_flow(stages, ncols=6, s=1.0, name="fig_methodology")
    _draw_flow(stages, ncols=3, s=1.15, name="fig_methodology_report", heading=False)
    _draw_flow(stages, ncols=6, s=1.0, name="fig_methodology_journal", heading=False)


def _draw_flow(stages, ncols, s, name, heading=True):
    """Draw the stage columns in rows of ncols. s scales box sizes and fonts together."""
    from matplotlib.patches import FancyArrowPatch

    col_w, gap, x0 = 2.3 * s, (0.3 if ncols > 3 else 0.55) * s, 0.35
    box_h, box_gap, head_h = 0.98 * s, 0.18 * s, 0.62 * s
    band = lambda st: head_h + len(st[3]) * (box_h + box_gap) + 0.12 * s  # noqa: E731
    rows = [stages[i:i + ncols] for i in range(0, len(stages), ncols)]
    badge_h, row_gap = 0.62 * s, 0.55 * s
    row_h = [max(band(st) for st in r) + (badge_h + 0.3 * s if any(st[4] for st in r) else 0) for r in rows]
    top0 = 1.65 if heading else 0.25
    W = 2 * x0 + ncols * col_w + (ncols - 1) * gap
    H = top0 + sum(row_h) + row_gap * (len(rows) - 1) + 0.25
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    if heading:
        ax.text(x0, H - 0.45, "From open data to verified, explainable results", fontsize=19, fontweight="bold", va="top")
        ax.text(x0, H - 1.0, "Study pipeline. Every step is a script; every number in the report traces back to a "
                "source file. Badges mark the verification and validation checks.", fontsize=10.5, color=INK2, va="top")
    geo = []  # (x_left, x_right, top, band_h) per stage
    top = H - top0
    for r, row in enumerate(rows):
        for c, (title, col, title_ink, boxes, check) in enumerate(row):
            x = x0 + c * (col_w + gap)
            bh = band((title, col, title_ink, boxes, check))
            ax.add_patch(FancyBboxPatch((x, top - bh), col_w, bh, boxstyle=f"round,pad=0,rounding_size={0.18 * s}",
                                        facecolor=col + "14", edgecolor=col + "55", linewidth=1.2))
            ax.add_patch(FancyBboxPatch((x + 0.1 * s, top - 0.5 * s), col_w - 0.2 * s, 0.4 * s,
                                        boxstyle=f"round,pad=0,rounding_size={0.2 * s}", facecolor=col, edgecolor="none"))
            ax.text(x + col_w / 2, top - 0.3 * s, title, ha="center", va="center", fontsize=11.5 * s,
                    fontweight="bold", color=title_ink)
            y = top - head_h
            for head, body in boxes:
                ax.add_patch(FancyBboxPatch((x + 0.12 * s, y - box_h), col_w - 0.24 * s, box_h,
                                            boxstyle=f"round,pad=0,rounding_size={0.1 * s}", facecolor="#ffffff",
                                            edgecolor=GRID, linewidth=1))
                ax.add_patch(FancyBboxPatch((x + 0.12 * s, y - box_h), 0.07 * s, box_h, boxstyle="square,pad=0",
                                            facecolor=col, edgecolor="none"))
                ax.text(x + 0.3 * s, y - 0.17 * s, head, fontsize=10 * s, fontweight="bold", va="top", color=INK)
                ax.text(x + 0.3 * s, y - 0.45 * s, body, fontsize=8.3 * s, va="top", color=INK2, linespacing=1.25)
                y -= box_h + box_gap
            if check:
                cy = top - bh - 0.25 * s
                ax.add_patch(FancyBboxPatch((x + 0.1 * s, cy - badge_h), col_w - 0.2 * s, badge_h,
                                            boxstyle=f"round,pad=0,rounding_size={0.12 * s}", facecolor="#e9f5e9",
                                            edgecolor="#008300", linewidth=1))
                ax.text(x + 0.27 * s, cy - badge_h / 2, "✓", fontsize=15 * s, color="#008300", va="center",
                        fontweight="bold")
                ax.text(x + 0.55 * s, cy - badge_h / 2, check, fontsize=8.2 * s, color=INK, va="center", linespacing=1.2)
            geo.append((x, x + col_w, top, bh))
        top -= row_h[r] + row_gap
    arrow = dict(arrowstyle="-|>", mutation_scale=18 * s, color=INK2, linewidth=1.6)
    for i in range(len(geo) - 1):
        (a0, a1, at, ab), (b0, b1, bt, bb) = geo[i], geo[i + 1]
        if (i + 1) % ncols:  # same row: straight arrow at a fixed height
            yy = at - 1.75 * s
            ax.add_patch(FancyArrowPatch((a1 - 0.02, yy), (b0 + 0.02, yy), **arrow))
        else:  # row break: elbow from the bottom of the last band to the top of the next row's first band
            ymid = bt + row_gap / 2 + 0.05
            xa = (a0 + a1) / 2
            xb = (b0 + b1) / 2
            ya = at - ab - (badge_h + 0.3 * s if stages[i][4] else 0)
            ax.plot([xa, xa, xb], [ya - 0.05, ymid, ymid], color=INK2, linewidth=1.6, solid_capstyle="round")
            ax.add_patch(FancyArrowPatch((xb, ymid), (xb, bt + 0.02), **arrow))
    save(fig, name)


# ---------------------------------------------------------------- Figure 6: why shared parameters cancel
SHARED_NAMES = {"ef_steel": "Steel", "ef_aluminium": "Aluminium", "ef_concrete": "Concrete", "ef_polymer": "Polymers",
                "ef_copper": "Copper"}


def fig_cancellation():
    import model
    import params
    import analysis
    from scipy.stats import spearmanr

    c = pd.read_csv(RES / "cancellation.csv")
    sh = c[c.shared].sort_values("sharing_factor_R", ascending=False)
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.0), gridspec_kw={"width_ratios": [0.9, 1.0, 1.15]})
    ax = axes[0]
    y = np.arange(len(sh))
    ax.barh(y, sh.sharing_factor_R, color=COL["pv_minus_wind"], height=0.55)
    ax.axvline(1, color=INK2, linewidth=0.9, linestyle="--")
    for yy, v in zip(y, sh.sharing_factor_R):
        ax.text(v + 0.02, yy, f"{v:.3f}" if v < 0.01 else f"{v:.2f}", va="center", fontsize=9.5)
    ax.set_yticks(y, [SHARED_NAMES.get(p, p) for p in sh.parameter], fontsize=10, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 1.75)
    ax.set_xlabel("sharing factor  R = (a − b)² / (a² + b²)")
    ax.grid(axis="y", visible=False)
    ax.text(1.04, (len(sh) - 1) / 2, "R = 1:\nsharing\nchanges\nnothing", fontsize=8, color=INK2, ha="left", va="center")
    ax.set_title("a  Shared factors cancel when a ≈ b", fontsize=10.5)
    ax = axes[1]
    d = c.dropna(subset=["S1_exact_diff"])
    ax.plot([0, 0.5], [0, 0.5], color=GRID, linewidth=1.5, zorder=1)
    ax.scatter(d.S1_exact_diff.clip(lower=0), d.lin_share_diff, s=36, color=COL["pv_minus_wind"], edgecolor=SURFACE, zorder=3)
    for r in d[d.lin_share_diff > 0.03].itertuples():
        ax.annotate(NICE_P.get(r.parameter, r.parameter), (max(r.S1_exact_diff, 0), r.lin_share_diff), xytext=(6, -3),
                    textcoords="offset points", fontsize=8, color=INK2)
    rho = spearmanr(d.lin_share_diff, d.S1_exact_diff).statistic
    ax.text(0.02, 0.97, f"Spearman ρ = {rho:.2f}", transform=ax.transAxes, va="top", fontsize=9.5)
    ax.set_xlim(0, 0.5)
    ax.set_ylim(0, 0.5)
    ax.set_xlabel("exact first-order Sobol index of PV − wind")
    ax.set_ylabel("linearised share from the rule")
    ax.set_title("b  The rule predicts the exact shares", fontsize=10.5)
    ax = axes[2]
    n = analysis.N_MC
    s1 = params.sample(n, np.random.default_rng(analysis.SEED))
    s2 = params.sample(n, np.random.default_rng(analysis.SEED + 7))
    pv = np.asarray(model.totals(s1)["pv"]) * 1000
    dj = pv - np.asarray(model.totals(s1)["wind"]) * 1000
    di = pv - np.asarray(model.totals(s2)["wind"]) * 1000
    bins = np.linspace(-4, 40, 75)
    ax.hist(dj, bins, color=COL["pv_minus_wind"], alpha=0.6, label=f"joint: SD {dj.std():.1f}, P(wind < PV) = {np.mean(dj > 0):.1%}")
    ax.hist(di, bins, histtype="step", color=INK, linewidth=1.5, label=f"independent: SD {di.std():.1f}, P = {np.mean(di > 0):.1%}")
    ax.axvline(0, color=INK2, linewidth=0.9)
    ax.set_yticks([])
    ax.set_xlabel("PV − wind  (g CO₂e/kWh)")
    ax.legend(loc="upper right", fontsize=8.5)
    ax.set_title("c  Ignoring sharing widens the difference", fontsize=10.5)
    ax.grid(axis="y", visible=False)
    headline(fig, "A first-order rule tells which shared uncertainties cancel in a comparison",
             "Sharing factor R compares the variance a parameter adds when two systems share one draw (a − b)² with "
             "independent draws (a² + b²); a, b = absolute sensitivities of the two systems")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig6_cancellation")


# ---------------------------------------------------------------- Figure 7: tail sensitivity
def fig_tail():
    t = pd.read_csv(RES / "tail_vs_mean.csv")
    spec = [("wind", "Onshore wind: upper 10 % of runs", COL["wind"]), ("pv", "Utility PV: upper 10 % of runs", COL["pv"]),
            ("pv_minus_wind", "PV − wind: the 10 % of runs closest to wind", COL["pv_minus_wind"])]
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.9))
    for ax, (key, title, col) in zip(axes, spec):
        d = t[t.target == key].copy()
        d["m"] = d[["ST_whole", "ST_tail"]].max(axis=1)
        d = d.sort_values("m", ascending=False).head(6).iloc[::-1]
        y = np.arange(len(d))
        ax.hlines(y, d.ST_whole, d.ST_tail, color=GRID, linewidth=3, zorder=1)
        ax.plot(d.ST_whole, y, "o", color=MUTED, markersize=8, markeredgecolor=SURFACE, label="whole distribution", zorder=2)
        ax.plot(d.ST_tail, y, "o", color=col, markersize=9, markeredgecolor=SURFACE, label="tail", zorder=3)
        ax.set_yticks(y, [NICE_P.get(p, p) for p in d.parameter], fontsize=9, color=INK)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(0, 0.95)
        ax.set_xlabel("Sobol total-order index")
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", visible=False)
    axes[0].legend(loc="lower right", fontsize=8.5)
    headline(fig, "The tail has the same culprits, with different weights",
             "Total-order indices of threshold-excess outputs (zero outside the tail) vs the whole distribution; "
             "wind lifetime matters far more where PV comes closest to wind")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig7_tail")


# ---------------------------------------------------------------- Figure 8: explanations under correlated inputs
CORR_NICE = {"steel_mount": "PV mounting steel", "irradiation": "PV irradiation", "lifetime_wind": "Wind lifetime",
             "lifetime_pv": "PV lifetime", "performance_ratio": "PV performance ratio", "cf_wind": "Wind capacity factor",
             "ef_steel": "Steel factor", "ef_aluminium": "Aluminium factor"}
CORR_METHOD_COL = {
    "SHAP covariance (path-dependent)": PALETTE[3], "SHAP covariance (interventional)": PALETTE[1],
    "SHAP mean|phi| (path-dependent)": PALETTE[4], "SHAP mean|phi| (interventional)": PALETTE[7],
    "permutation importance": PALETTE[5], "Sobol ignoring dependence": MUTED, "linear rule (analytic)": INK}


def fig_correlated():
    ex = pd.read_csv(RES / "shapley_exact.csv")
    ml = pd.read_csv(RES / "shapley_ml.csv")
    sm = pd.read_csv(RES / "shapley_summary.csv")
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4), gridspec_kw={"width_ratios": [1.05, 1.1, 1.15]})
    ax = axes[0]
    show = {"performance_ratio": PALETTE[1], "lifetime_wind": PALETTE[6], "lifetime_pv": PALETTE[2],
            "steel_mount": INK2, "irradiation": PALETTE[3]}
    for nm, g in ex.groupby("parameter"):
        g = g.sort_values("rho")
        col = show.get(nm, GRID)
        ax.plot(g.rho, g.shapley_exact, "-o", color=col, linewidth=2.2 if nm in show else 1.2, markersize=5,
                markeredgecolor=SURFACE)
        if nm in show:
            ax.text(0.92, g.shapley_exact.iloc[-1], CORR_NICE[nm], fontsize=8.3, va="center", color=INK2)
    ax.set_xlim(-0.02, 1.25)
    ax.set_xlabel("correlation strength ρ (three assumed pairs)")
    ax.set_ylabel("exact Shapley effect (share of variance)")
    ax.set_title("a  Dependence moves credit between inputs", fontsize=10.5)
    ax = axes[1]
    order = ["Sobol ignoring dependence", "SHAP mean|phi| (interventional)", "SHAP mean|phi| (path-dependent)",
             "SHAP covariance (interventional)", "SHAP covariance (path-dependent)", "permutation importance",
             "linear rule (analytic)"]
    for meth in order:
        g = sm[sm.method == meth].sort_values("rho")
        ax.plot(g.rho, g.tv_distance, "-o", color=CORR_METHOD_COL[meth], linewidth=2.2 if meth.startswith(("SHAP cov", "perm", "linear")) else 1.4,
                markersize=5, markeredgecolor=SURFACE, linestyle="--" if meth.startswith("linear") else "-", label=meth)
    ax.set_xlabel("correlation strength ρ")
    ax.set_ylabel("distance to exact Shapley effects\n(total variation, 0 = identical)")
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, columnspacing=1.0)
    ax.set_title("b  How far each explanation is from the exact answer", fontsize=10.5)
    ax = axes[2]
    hi = ex.rho.max()
    e = ex[ex.rho == hi].set_index("parameter").shapley_exact
    names = list(e.sort_values().index)
    y = np.arange(len(names))
    ax.barh(y, e.reindex(names), color=GRID, height=0.75, label="exact Shapley effect")
    pick = ["SHAP covariance (path-dependent)", "SHAP covariance (interventional)", "permutation importance",
            "Sobol ignoring dependence"]
    for k, meth in enumerate(pick):
        s = ml[(ml.rho == hi) & (ml.method == meth)].groupby("parameter").share.mean().reindex(names)
        ax.plot(s, y + (k - 1.5) * 0.17, "o", color=CORR_METHOD_COL[meth], markersize=6, markeredgecolor=SURFACE,
                label=meth)
    ax.set_yticks(y, [CORR_NICE[n] for n in names], fontsize=9, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("share of variance")
    ax.legend(fontsize=7, loc="lower right")
    ax.set_title(f"c  At ρ = {hi:g}, parameter by parameter", fontsize=10.5)
    headline(fig, "Correlation changes who gets the credit; SHAP copes better than permutation importance or naive Sobol",
             "PV − wind, 8 parameters, three assumed correlated pairs; exact = Shapley effects (nested Monte Carlo); the spread of "
             "PV − wind stays about the same. Gradient boosting explained by SHAP (two modes) and permutation importance; mean of 3 repetitions")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig8_correlated")


# ---------------------------------------------------------------- Graphical abstract (13 x 5 cm ratio)
def fig_graphical_abstract():
    mc = pd.read_csv(RES / "mc_totals.csv")
    sw = pd.read_csv(RES / "sobol_wind.csv").set_index("parameter").ST
    sp = pd.read_csv(RES / "sobol_pv.csv").set_index("parameter").ST
    sg = pd.read_csv(RES / "sobol_pv_minus_wind.csv").set_index("parameter").ST
    xs = pd.read_csv(RES / "xai_summary.csv")
    xs = xs[(xs.model == "gradient boosting") & (xs.n_train == 1000)]
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 4.0), gridspec_kw={"width_ratios": [1.15, 1, 0.9]})
    ax = axes[0]
    for i, k in enumerate(SYSTEMS):
        y = len(SYSTEMS) - 1 - i
        lo, med, hi = np.percentile(mc[k], [2.5, 50, 97.5])
        ax.plot([lo, hi], [y, y], color=COL[k], linewidth=7, solid_capstyle="round", alpha=0.35)
        ax.plot(med, y, "o", color=COL[k], markersize=13, markeredgecolor=SURFACE, markeredgewidth=2)
        ax.text(med, y + 0.27, f"{med:.0f}", ha="center", fontsize=14, fontweight="bold")
    ax.set_xscale("log")
    ax.set_xlim(8, 700)
    ax.set_xticks([10, 30, 100, 300], ["10", "30", "100", "300"])
    ax.set_yticks(range(len(SYSTEMS)), [LABEL[k] for k in SYSTEMS[::-1]], fontsize=9.5, color=INK)
    ax.set_ylim(-0.6, 2.7)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("g CO\u2082e per kWh (median, 95% interval)", fontsize=8.5)
    ax.set_title("1  Open-data LCA, Italy", fontsize=10.5)
    ax = axes[1]
    vals = [sw["ef_steel"], sp["ef_steel"], sg["ef_steel"]]
    cols = [COL["wind"], COL["pv"], COL["pv_minus_wind"]]
    ax.bar(range(3), vals, color=cols, width=0.62)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.012, f"{v:.0%}", ha="center", fontsize=13, fontweight="bold")
    ax.set_xticks(range(3), ["wind", "PV", "PV \u2212 wind"], fontsize=9.5, color=INK)
    ax.set_ylim(0, 0.52)
    ax.set_yticks([])
    ax.grid(visible=False)
    ax.set_title("2  Steel factor: share of variance\n(cancels in the comparison)", fontsize=10.5)
    ax = axes[2]
    ax.axis("off")
    ax.set_title("3  ML explanations", fontsize=10.5)
    ax.text(0.02, 0.78, "right drivers", fontsize=13, fontweight="bold", color="#008300", transform=ax.transAxes)
    ax.text(0.02, 0.66, f"rank agreement \u03c1 = {xs.spearman.min():.2f}\u2013{xs.spearman.max():.2f}", fontsize=9.5,
            color=INK2, transform=ax.transAxes)
    ax.text(0.02, 0.40, "wrong weights", fontsize=13, fontweight="bold", color="#e34948", transform=ax.transAxes)
    ax.text(0.02, 0.28, f"shares off by up to\n{xs.max_abs_share_error.max():.2f} of total variance", fontsize=9.5,
            color=INK2, transform=ax.transAxes, linespacing=1.3)
    fig.tight_layout()
    save(fig, "fig_graphical_abstract")


if __name__ == "__main__":
    fig_flowchart()
    fig_graphical_abstract()
    if (RES / "cancellation.csv").exists():
        fig_cancellation()
    if (RES / "tail_vs_mean.csv").exists():
        fig_tail()
    if (RES / "shapley_summary.csv").exists():
        fig_correlated()
    if (RES / "xai_shares.csv").exists():
        fig_xai()
    fig_summary_card()
    fig_distributions()
    fig_contributions()
    fig_sobol()
    if (RES / "surrogate_performance.csv").exists():
        fig_surrogates()
