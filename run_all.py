"""Is U.S. chipmaking really growing?  Run the full analysis.

Usage:  python run_all.py
Reads data/ and writes tables, figures, and a results summary to outputs/.
"""
import json
from pathlib import Path

from src import data_loader, analysis, charts, text_classifier

ROOT = Path(__file__).resolve().parent
FIG = ROOT / "outputs" / "figures"
TAB = ROOT / "outputs" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)


def main():
    print("1/6  Loading and checking data")
    df = data_loader.load_monthly()
    other = data_loader.load_other()
    for m in data_loader.validate(df):
        print("     " + m)
    df.to_csv(TAB / "monthly_panel.csv")

    print("2/6  Descriptive growth")
    annual = analysis.annual_construction(df)
    annual.to_csv(TAB / "construction_annual.csv")
    ytd = analysis.ytd_comparison(df)
    cagr = analysis.cagr_table(df)
    cagr.to_csv(TAB / "cagr_before_after.csv", index=False)
    charts.construction_annual(annual, FIG / "01_construction_annual.png")
    charts.output_and_jobs(df, FIG / "03_output_and_jobs.png")

    print("3/6  Interrupted time series (CHIPS Act test + robustness checks)")
    its, fits = analysis.its_suite(df)
    its.to_csv(TAB / "its_results.csv", index=False)
    charts.its_plot(fits["constr_mfg_saar"].div(1000), "Construction spending vs. a no-CHIPS counterfactual",
                    "$ billions, seasonally adjusted annual rate", FIG / "02_its_construction.png")
    charts.its_plot(fits["ip_semis"], "Chip production vs. a no-CHIPS counterfactual",
                    "Index, 2022 = 100", FIG / "02b_its_production.png")
    charts.its_plot(fits["jobs_semis"], "Chip jobs vs. a no-CHIPS counterfactual",
                    "Thousands of employees", FIG / "02c_its_jobs.png")

    print("4/6  Regional share, fab delays, and 2030 scenarios")
    delays = analysis.project_delays(other["projects"])
    delays["table"].to_csv(TAB / "project_delays.csv", index=False)
    scen, assumptions = analysis.share_scenarios(other["regional"], other["us_share"], delays["mean_delay_years"])
    scen.to_csv(TAB / "share_scenarios.csv", index=False)
    charts.regional_capacity(other["regional"], FIG / "04_regional_capacity.png")
    charts.share_scenarios(other["us_share"], scen, FIG / "05_share_scenarios.png")
    charts.project_delays(delays["table"], FIG / "06_project_delays.png")

    print("5/6  Forecast of chip production")
    fc_summary, forecast, holdout = analysis.forecast_production(df)
    forecast.to_csv(TAB / "production_forecast.csv")
    holdout.to_csv(TAB / "forecast_holdout.csv")
    charts.production_forecast(df, forecast, FIG / "08_production_forecast.png")

    print("6/6  Classifying fab news (keyword rules; LLM if ANTHROPIC_API_KEY is set)")
    news, scores, cm, by_year = text_classifier.classify(other["news"])
    news.to_csv(TAB / "news_classified.csv", index=False)
    cm.to_csv(TAB / "news_confusion_matrix.csv")
    charts.news_by_year(by_year, FIG / "07_news_by_type.png")

    main_its = its[its["test"].str.startswith("Main")].set_index("series")
    summary = {
        "data_through": f"{df['constr_mfg_nsa'].dropna().index.max():%b %Y}",
        "construction_annual_busd": annual["total_busd"].to_dict(),
        "construction_ytd": ytd,
        "cagr_before_after": cagr.to_dict(orient="records"),
        "its_main": main_its[["level_jump_pct", "level_p", "slope_change_pct_per_year", "slope_p",
                              "pre_trend_pct_per_year", "r2"]].to_dict(orient="index"),
        "project_delays": {k: v for k, v in delays.items() if k != "table"},
        "share_scenarios_2030": scen[scen["year"] == 2030].iloc[0].to_dict(),
        "share_assumptions": assumptions,
        "forecast": fc_summary,
        "news_classifier": scores,
    }
    (ROOT / "outputs" / "results_summary.json").write_text(json.dumps(summary, indent=2, default=str))

    print("\nDone. Key results:")
    print(f"  Construction, latest YTD ({ytd['through']}): ${ytd['ytd_busd']}B, {ytd['change_pct']}% vs. prior year")
    for s, r in main_its.iterrows():
        print(f"  ITS {s}: level jump {r.level_jump_pct}% (p={r.level_p}), slope change {r.slope_change_pct_per_year}%/yr (p={r.slope_p})")
    print(f"  Fab projects delayed: {delays['n_delayed']} of {delays['n_projects']}, mean delay {delays['mean_delay_years']} years")
    s30 = summary["share_scenarios_2030"]
    print(f"  U.S. share 2030: A {s30['A_recent_pace']}%, B {s30['B_announced_projects']}%, C {s30['C_announced_with_delays']}%")
    print(f"  Forecast best model: {fc_summary['best_model']} (MAPE {fc_summary['mape_pct']})")
    print(f"  News classifier: {scores['keyword']}")
    print(f"\nTables: {TAB}\nFigures: {FIG}\nSummary: {ROOT / 'outputs' / 'results_summary.json'}")


if __name__ == "__main__":
    main()
