"""Figures saved to outputs/figures/ (PNG, 200 dpi)."""
import matplotlib
matplotlib.use("Agg")  # works without a display
import matplotlib.pyplot as plt
import pandas as pd

NAVY, ORANGE, GRAY, LIGHT = "#14213D", "#E08A3C", "#8A93A3", "#F3D9BF"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 100})


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def construction_annual(annual, path):
    fig, ax = plt.subplots(figsize=(10, 5))
    years = annual.index.tolist()
    partial = annual["months"] < 12
    colors = [GRAY if y < 2022 else ORANGE for y in years]
    vals = [annual.loc[y, "annualized_busd"] if partial.loc[y] else annual.loc[y, "total_busd"] for y in years]
    bars = ax.bar([str(y) + ("*" if partial.loc[y] else "") for y in years], vals, color=colors)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 3, f"{v:.0f}", ha="center", fontsize=9)
    ax.set_ylabel("$ billions per year")
    ax.set_title("U.S. manufacturing construction spending")
    ax.text(0, -0.14, "Gray: before CHIPS Act. Orange: 2022 on. *Partial year, annualized. Source: Census via FRED (TLMFGCON).",
            transform=ax.transAxes, fontsize=8, color="#555")
    _save(fig, path)


def its_plot(fit, title, ylabel, path, event_date="2022-08-09"):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(fit.index, fit["actual"], color=NAVY, lw=1.6, label="Actual")
    ax.plot(fit.index, fit["fitted"], color=ORANGE, lw=2, label="Model fit")
    post = fit.index >= event_date
    ax.plot(fit.index[post], fit["counterfactual"][post], color=GRAY, lw=2, ls="--",
            label="Model without CHIPS break (counterfactual)")
    ax.axvline(pd.Timestamp(event_date), color=ORANGE, ls=":", lw=1.5)
    lo, hi = ax.get_ylim()
    ax.text(pd.Timestamp(event_date), lo + (hi - lo) * 0.03, " CHIPS Act signed", color=ORANGE, va="bottom", fontsize=9)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.legend(frameon=False, loc="upper left", fontsize=9, bbox_to_anchor=(0, 0.92))
    _save(fig, path)


def output_and_jobs(df, path):
    fig, ax = plt.subplots(figsize=(10, 5))
    base = df.loc["2015"].mean()
    ax.plot(df.index, df["ip_semis"] / base["ip_semis"] * 100, color=NAVY, lw=1.8, label="Chip production index")
    ax.plot(df.index, df["jobs_semis"] / base["jobs_semis"] * 100, color=ORANGE, lw=1.8, label="Chip and component jobs")
    ax.axvline(pd.Timestamp("2022-08-09"), color=GRAY, ls=":", lw=1.5)
    ax.axhline(100, color="#ccc", lw=1)
    ax.set_ylabel("Index, 2015 average = 100")
    ax.set_title("Output kept rising; jobs did not")
    ax.legend(frameon=False)
    ax.text(0, -0.14, "Sources: Federal Reserve IPG3344S; BLS CES3133440001 (NAICS 3344), via FRED.",
            transform=ax.transAxes, fontsize=8, color="#555")
    _save(fig, path)


def regional_capacity(regional, path):
    r = regional.sort_values("capacity_2025_mwpm")
    fig, ax = plt.subplots(figsize=(9, 4.8))
    colors = [ORANGE if x == "Americas" else NAVY for x in r["region"]]
    ax.barh(r["region"], r["capacity_2025_mwpm"], color=colors)
    total = regional["capacity_2025_mwpm"].sum()
    for i, (v, g) in enumerate(zip(r["capacity_2025_mwpm"], r["growth_2025_pct"])):
        ax.text(v + 0.1, i, f"{v:.1f}M  ({v / total * 100:.0f}% share, +{g}% growth)", va="center", fontsize=9)
    ax.set_xlabel("Million wafers per month (200mm equivalent), 2025 projection")
    ax.set_title("Global fab capacity by region, 2025")
    ax.set_xlim(0, 14)
    ax.text(0, -0.18, "Source: SEMI World Fab Forecast press release, June 18 2024.", transform=ax.transAxes, fontsize=8, color="#555")
    _save(fig, path)


def share_scenarios(us_share, scen, path):
    fig, ax = plt.subplots(figsize=(10, 5))
    hist = us_share[us_share["type"] == "actual"]
    ax.plot(hist["year"], hist["us_share_pct"], "o-", color=NAVY, lw=2, label="Actual U.S. share (SIA/BCG)")
    ax.plot(scen["year"], scen["A_recent_pace"], color=GRAY, lw=2, label="A: recent pace (SEMI growth rates)")
    ax.plot(scen["year"], scen["B_announced_projects"], color=ORANGE, lw=2, label="B: all announced projects on time")
    ax.plot(scen["year"], scen["C_announced_with_delays"], color=ORANGE, lw=2, ls="--", label="C: announced projects with average delay")
    ax.scatter([2032], [14], color=ORANGE, marker="D", zorder=5)
    ax.text(2032, 14.5, "SIA/BCG 2032\nprojection: 14%", ha="center", fontsize=9, color=ORANGE)
    for _, r in scen[scen["year"] == scen["year"].max()].iterrows():
        for col in ["A_recent_pace", "B_announced_projects", "C_announced_with_delays"]:
            ax.text(r["year"] + 0.2, r[col], f"{r[col]:.1f}%", va="center", fontsize=9)
    ax.text(2019.3, 15.2, "Down from 37% in 1990", fontsize=9, color=NAVY)
    ax.set_xlim(2019, 2033.5)
    ax.set_ylim(0, 17)
    ax.set_ylabel("Share of global fab capacity, %")
    ax.set_title("U.S. share of global chip capacity: history and 2030 scenarios")
    ax.legend(frameon=False, fontsize=9)
    ax.text(0, -0.14, "2025 starting point is SEMI's Americas share (9.5%). Scenarios computed in src/analysis.py.",
            transform=ax.transAxes, fontsize=8, color="#555")
    _save(fig, path)


def project_delays(table, path):
    t = table.sort_values("delay_years")
    fig, ax = plt.subplots(figsize=(9, 4.5))
    labels = t["company"] + " " + t["project"]
    for i, (o, c) in enumerate(zip(t["original_production_year"], t["current_expected_production_year"])):
        ax.plot([o, c], [i, i], color=GRAY, lw=3)
        ax.scatter(o, i, color=NAVY, s=60, zorder=3)
        ax.scatter(c, i, color=ORANGE, s=60, zorder=3)
        ax.text(c + 0.15, i, f"+{c - o} yr", va="center", fontsize=9)
    ax.set_yticks(range(len(t)))
    ax.set_yticklabels(labels)
    ax.set_xlabel("Production start year")
    ax.set_title("Major U.S. fab projects: planned vs. current start")
    ax.scatter([], [], color=NAVY, label="Originally planned")
    ax.scatter([], [], color=ORANGE, label="Current expectation")
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    ax.text(0, -0.2, "Source: CRS report R49031 (July 14 2026).", transform=ax.transAxes, fontsize=8, color="#555")
    _save(fig, path)


def news_by_year(by_year, path):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    colors = {"award": NAVY, "delay": ORANGE, "progress": GRAY}
    bottom = None
    for col in ["award", "delay", "progress"]:
        if col in by_year:
            ax.bar(by_year.index.astype(str), by_year[col], bottom=bottom, color=colors[col], label=col.capitalize())
            bottom = by_year[col] if bottom is None else bottom + by_year[col]
    ax.set_ylabel("Number of events")
    ax.set_title("Fab news events by type")
    ax.legend(frameon=False)
    _save(fig, path)


def production_forecast(df, forecast, path):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df.index, df["ip_semis"], color=NAVY, lw=1.6, label="Actual")
    ax.plot(forecast.index, forecast["forecast"], color=ORANGE, lw=2, label="Forecast")
    ax.fill_between(forecast.index, forecast["lower_95"], forecast["upper_95"], color=LIGHT, alpha=0.7, label="95% interval")
    ax.set_ylabel("Index, 2022 = 100")
    ax.set_title("U.S. chip production index: forecast to 2030")
    ax.legend(frameon=False, loc="upper left")
    _save(fig, path)
