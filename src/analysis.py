"""Analysis steps: descriptive growth, interrupted time series, forecasting, scenarios, delays."""
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.arima.model import ARIMA

CHIPS_SIGNED = pd.Timestamp("2022-08-09")
POST_START = pd.Timestamp("2022-09-01")   # first full month after the CHIPS Act was signed
POLICY_SHIFT = pd.Timestamp("2025-07-01")  # tax credit raised (Jul 4 2025), Intel equity deal (Aug 2025)
WINDOW_END = pd.Timestamp("2025-12-01")    # main study window: Jan 2015 - Dec 2025


# ---------------------------------------------------------------- 1. Descriptive growth
def annual_construction(df: pd.DataFrame) -> pd.DataFrame:
    """Annual manufacturing construction spending in $ billions (sum of monthly NSA values)."""
    g = df["constr_mfg_nsa"].groupby(df.index.year)
    out = pd.DataFrame({"months": g.count(), "total_busd": g.sum() / 1000})
    # Partial year: annualize at the year-to-date pace
    out["annualized_busd"] = out["total_busd"] * 12 / out["months"]
    out.index.name = "year"
    return out.round(1)


def ytd_comparison(df: pd.DataFrame) -> dict:
    """Compare the latest year-to-date with the same months one year earlier."""
    s = df["constr_mfg_nsa"].dropna()
    last = s.index.max()
    this = s[(s.index.year == last.year) & (s.index.month <= last.month)].sum()
    prev = s[(s.index.year == last.year - 1) & (s.index.month <= last.month)].sum()
    return {
        "through": f"{last:%b %Y}",
        "ytd_busd": round(this / 1000, 1),
        "prior_ytd_busd": round(prev / 1000, 1),
        "change_pct": round((this / prev - 1) * 100, 1),
    }


def cagr_table(df: pd.DataFrame) -> pd.DataFrame:
    """Compound annual growth of annual averages: 2015-2021 (before) vs 2021-2025 (after)."""
    rows = []
    names = {"constr_mfg_saar": "Manufacturing construction ($)",
             "ip_semis": "Chip production index",
             "jobs_semis": "Chip and component jobs"}
    annual = df[list(names)].groupby(df.index.year).mean()
    for col, label in names.items():
        pre = (annual.loc[2021, col] / annual.loc[2015, col]) ** (1 / 6) - 1
        post = (annual.loc[2025, col] / annual.loc[2021, col]) ** (1 / 4) - 1
        rows.append({"series": label,
                     "avg_2015": round(annual.loc[2015, col], 1),
                     "avg_2021": round(annual.loc[2021, col], 1),
                     "avg_2025": round(annual.loc[2025, col], 1),
                     "cagr_2015_2021_pct": round(pre * 100, 1),
                     "cagr_2021_2025_pct": round(post * 100, 1)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 2. Interrupted time series
def _its_design(df, y_col, break_date, start, end, second_break=None):
    d = df.loc[start:end].dropna(subset=[y_col, "constr_nonres_ex_mfg_saar", "treasury_10y"]).copy()
    d["y"] = np.log(d[y_col])
    d["t"] = np.arange(len(d))
    d["post"] = (d.index >= break_date).astype(int)
    t0 = d.loc[d["post"] == 1, "t"].min()
    d["t_after"] = np.where(d["post"] == 1, d["t"] - t0, 0)
    d["log_nonres_ex_mfg"] = np.log(d["constr_nonres_ex_mfg_saar"])
    cols = ["t", "post", "t_after", "log_nonres_ex_mfg", "treasury_10y"]
    if second_break is not None:
        d["post2"] = (d.index >= second_break).astype(int)
        t1 = d.loc[d["post2"] == 1, "t"].min()
        d["t_after2"] = np.where(d["post2"] == 1, d["t"] - t1, 0)
        cols += ["post2", "t_after2"]
    return d, cols


def run_its(df, y_col, break_date=POST_START, start="2015-01-01", end=WINDOW_END, second_break=None):
    """Segmented regression on log(y) with Newey-West (HAC, 12 lags) standard errors.

    level_jump_pct: immediate change in level at the break.
    slope_change_pct_per_year: change in the growth rate after the break.
    """
    d, cols = _its_design(df, y_col, break_date, start, end, second_break)
    X = sm.add_constant(d[cols])
    model = sm.OLS(d["y"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    res = {
        "series": y_col,
        "break": f"{pd.Timestamp(break_date):%Y-%m}",
        "sample": f"{d.index.min():%Y-%m} to {d.index.max():%Y-%m}",
        "n_months": int(len(d)),
        "pre_trend_pct_per_year": round((np.exp(model.params["t"] * 12) - 1) * 100, 1),
        "level_jump_pct": round((np.exp(model.params["post"]) - 1) * 100, 1),
        "level_p": round(model.pvalues["post"], 4),
        "slope_change_pct_per_year": round((np.exp(model.params["t_after"] * 12) - 1) * 100, 1),
        "slope_p": round(model.pvalues["t_after"], 4),
        "r2": round(model.rsquared, 3),
    }
    if second_break is not None:
        res["break2"] = f"{pd.Timestamp(second_break):%Y-%m}"
        res["level_jump2_pct"] = round((np.exp(model.params["post2"]) - 1) * 100, 1)
        res["level2_p"] = round(model.pvalues["post2"], 4)
        res["slope_change2_pct_per_year"] = round((np.exp(model.params["t_after2"] * 12) - 1) * 100, 1)
        res["slope2_p"] = round(model.pvalues["t_after2"], 4)
    # Counterfactual: same model with the break switched off
    X_cf = X.copy()
    for c in ["post", "t_after", "post2", "t_after2"]:
        if c in X_cf:
            X_cf[c] = 0
    fitted = pd.DataFrame({"actual": np.exp(d["y"]),
                           "fitted": np.exp(model.predict(X)),
                           "counterfactual": np.exp(model.predict(X_cf))}, index=d.index)
    return res, fitted


def its_suite(df):
    """Main tests plus robustness checks for each outcome series."""
    results, fits = [], {}
    for y in ["constr_mfg_saar", "ip_semis", "jobs_semis"]:
        main, fit = run_its(df, y)
        main["test"] = "Main: CHIPS Act (Sep 2022)"
        results.append(main)
        fits[y] = fit
        placebo, _ = run_its(df, y, break_date="2020-08-01", end="2022-07-01")
        placebo["test"] = "Placebo: Aug 2020, pre-CHIPS data only"
        results.append(placebo)
        alt, _ = run_its(df, y, break_date="2021-01-01")
        alt["test"] = "Alternative: Jan 2021 authorization"
        results.append(alt)
        lag, _ = run_its(df, y, break_date="2023-09-01")
        lag["test"] = "Lagged 12 months: Sep 2023"
        results.append(lag)
        shift, _ = run_its(df, y, end=df[y].dropna().index.max(), second_break=POLICY_SHIFT)
        shift["test"] = "Second break: mid-2025 policy shift (data through 2026)"
        results.append(shift)
    cols = ["series", "test", "break", "sample", "n_months", "pre_trend_pct_per_year",
            "level_jump_pct", "level_p", "slope_change_pct_per_year", "slope_p", "r2",
            "break2", "level_jump2_pct", "level2_p", "slope_change2_pct_per_year", "slope2_p"]
    return pd.DataFrame(results).reindex(columns=cols), fits


# ---------------------------------------------------------------- 3. Forecasting
def _mape(actual, pred):
    return float(np.mean(np.abs((actual - pred) / actual)) * 100)


def forecast_production(df, horizon_end="2030-12-01"):
    """Pick ARIMA vs. log-linear trend on a 2023-2025 holdout, then forecast the chip production index."""
    s = df["ip_semis"].dropna().asfreq("MS")
    train, test = s[:"2022-12-01"], s["2023-01-01":"2025-12-01"]
    scores = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        arima = ARIMA(np.log(train), order=(1, 1, 1), trend="t").fit()
        arima_pred = np.exp(arima.forecast(len(test)))
        arima_pred.index = test.index
    scores["ARIMA(1,1,1) with drift"] = _mape(test.values, arima_pred.values)
    t = np.arange(len(train))
    coef = np.polyfit(t, np.log(train.values), 1)
    t_test = np.arange(len(train), len(train) + len(test))
    trend_pred = pd.Series(np.exp(np.polyval(coef, t_test)), index=test.index)
    scores["Log-linear trend"] = _mape(test.values, trend_pred.values)
    best = min(scores, key=scores.get)

    # Refit the best model on all data and forecast to the horizon
    steps = len(pd.date_range(s.index.max(), horizon_end, freq="MS")) - 1
    future_idx = pd.date_range(s.index.max() + pd.offsets.MonthBegin(), periods=steps, freq="MS")
    if best.startswith("ARIMA"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = ARIMA(np.log(s), order=(1, 1, 1), trend="t").fit()
            fc = m.get_forecast(steps)
            mean = np.exp(fc.predicted_mean.values)
            ci = np.exp(fc.conf_int(alpha=0.05).values)
    else:
        tt = np.arange(len(s))
        c = np.polyfit(tt, np.log(s.values), 1)
        resid_sd = np.std(np.log(s.values) - np.polyval(c, tt))
        tf = np.arange(len(s), len(s) + steps)
        mean = np.exp(np.polyval(c, tf))
        ci = np.column_stack([mean * np.exp(-1.96 * resid_sd), mean * np.exp(1.96 * resid_sd)])
    forecast = pd.DataFrame({"forecast": mean, "lower_95": ci[:, 0], "upper_95": ci[:, 1]}, index=future_idx)
    holdout = pd.DataFrame({"actual": test, "arima": arima_pred, "trend": trend_pred})
    summary = {"holdout": "Jan 2023 - Dec 2025 (trained on Jan 2015 - Dec 2022)",
               "mape_pct": {k: round(v, 1) for k, v in scores.items()},
               "best_model": best,
               "latest": f"{s.index.max():%b %Y}: {s.iloc[-1]:.1f}",
               "forecast_dec_2030": round(float(forecast['forecast'].iloc[-1]), 1),
               "forecast_dec_2030_95ci": [round(float(forecast['lower_95'].iloc[-1]), 1),
                                          round(float(forecast['upper_95'].iloc[-1]), 1)]}
    return summary, forecast, holdout


# ---------------------------------------------------------------- 4. Delays (hype gap) and share scenarios
def project_delays(projects: pd.DataFrame) -> dict:
    p = projects.copy()
    p["delay_years"] = p["current_expected_production_year"] - p["original_production_year"]
    return {"table": p,
            "n_projects": int(len(p)),
            "n_delayed": int((p["delay_years"] > 0).sum()),
            "mean_delay_years": round(float(p["delay_years"].mean()), 2),
            "max_delay": f"{p.loc[p['delay_years'].idxmax(), 'company']} {p.loc[p['delay_years'].idxmax(), 'project']}: "
                         f"{int(p['delay_years'].max())} years"}


def share_scenarios(regional: pd.DataFrame, us_share: pd.DataFrame, mean_delay: float, target_year=2030):
    """Project the U.S. (Americas) share of global capacity under three growth paths."""
    world_2025 = regional["capacity_2025_mwpm"].sum()
    us_2025 = regional.loc[regional["region"] == "Americas", "capacity_2025_mwpm"].iloc[0]
    years = np.arange(2025, target_year + 1)
    # A. Recent pace: SEMI 2025 growth rates (Americas 5%, world 7%)
    us_g_recent = regional.loc[regional["region"] == "Americas", "growth_2025_pct"].iloc[0] / 100
    world_2024 = (regional["capacity_2025_mwpm"] / (1 + regional["growth_2025_pct"] / 100)).sum()
    world_g_recent = world_2025 / world_2024 - 1
    # B. Announced projects: SIA/BCG says U.S. capacity +203% 2022-2032 and share 10% -> 14%
    us_g_plan = 3.03 ** (1 / 10) - 1
    world_g_plan = (3.03 * 10 / 14) ** (1 / 10) - 1
    rows = []
    for y in years:
        n = y - 2025
        n_delayed = max(0.0, n - mean_delay)  # C. announced plan, but every project slips by the mean delay
        rows.append({
            "year": int(y),
            "A_recent_pace": us_2025 * (1 + us_g_recent) ** n / (world_2025 * (1 + world_g_recent) ** n) * 100,
            "B_announced_projects": us_2025 * (1 + us_g_plan) ** n / (world_2025 * (1 + world_g_plan) ** n) * 100,
            "C_announced_with_delays": us_2025 * (1 + us_g_plan) ** n_delayed / (world_2025 * (1 + world_g_plan) ** n) * 100,
        })
    table = pd.DataFrame(rows).round(2)
    assumptions = {
        "americas_share_2025_pct": round(us_2025 / world_2025 * 100, 1),
        "A_growth_us_world_pct": [round(us_g_recent * 100, 1), round(world_g_recent * 100, 1)],
        "B_growth_us_world_pct": [round(us_g_plan * 100, 1), round(world_g_plan * 100, 1)],
        "C_delay_years": mean_delay,
    }
    return table, assumptions
