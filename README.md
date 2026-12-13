# Is U.S. Chipmaking Really Growing?

GSBA 594 (AI & Machine Learning in Business Analytics) project by Mayo Olagbemi, University of San Diego.

This project tests whether U.S. semiconductor manufacturing grew after the 2022 CHIPS Act, both in absolute terms and as a share of global capacity. It uses only public data.

## What you need

- Python 3.9 or newer ([python.org](https://www.python.org/downloads/))
- About 5 minutes
- No internet connection and no API key. All the data is already in the `data/` folder.

## Easiest way: the Jupyter notebook

`chips_analysis.ipynb` runs the whole analysis and shows every table and chart on screen.

- **Jupyter (Anaconda Navigator, JupyterLab, or VS Code):** unzip the project (on Windows, right-click › **Extract All**). Open `chips_analysis.ipynb` from inside the `chips_project` folder. Click **Kernel › Restart & Run All**.
- **Google Colab (nothing to install):** go to colab.research.google.com, choose **File › Upload notebook**, and pick `chips_analysis.ipynb`. Click the folder icon on the left and upload `chips_project.zip` (don't unzip it). Then click **Runtime › Run all**. The first cell unzips it.

The first cell installs any missing libraries by itself.

## Run it from a terminal instead

1. **Unzip** the project folder somewhere easy, such as your Desktop.
2. **Open a terminal in that folder.**
   - Windows: open the folder in File Explorer, click the address bar, type `cmd`, and press Enter.
   - Mac: right-click the folder in Finder, then choose **New Terminal at Folder**.
3. **Install the libraries** (one time only):
   ```
   pip install -r requirements.txt
   ```
   If `pip` is not found, try `python -m pip install -r requirements.txt` (Windows) or `pip3 install -r requirements.txt` (Mac).
4. **Run the analysis:**
   ```
   python run_all.py
   ```
   On a Mac, use `python3 run_all.py` if `python` is not found.

It takes 10 to 30 seconds. The terminal prints six steps and then the key results.

## What you get

Everything is written to `outputs/`:

| Output | What it is |
|---|---|
| `outputs/results_summary.json` | Every headline number used in the report and slides |
| `outputs/figures/*.png` | 10 charts, ready for slides |
| `outputs/tables/its_results.csv` | All time-series tests, including robustness checks |
| `outputs/tables/construction_annual.csv` | Annual construction spending |
| `outputs/tables/cagr_before_after.csv` | Growth before vs. after |
| `outputs/tables/share_scenarios.csv` | U.S. share of global capacity, 2025 to 2030, three scenarios |
| `outputs/tables/project_delays.csv` | Planned vs. current start year for six major fabs |
| `outputs/tables/production_forecast.csv` | Chip production forecast to 2030 with 95% interval |
| `outputs/tables/news_classified.csv` | Fab news items with predicted labels |
| `outputs/tables/monthly_panel.csv` | The merged monthly dataset |

## Do I need the data files?

Yes. The code reads the files in `data/`, so keep the `data/` folder next to `run_all.py`. They are included in this zip, so the code runs without errors and without internet.

```
chips_project/
├── run_all.py            <- run this
├── update_data.py        <- optional: download newer FRED data
├── requirements.txt
├── README.md
├── data/
│   ├── data_dictionary.md   <- what every column means and where it came from
│   ├── fred/                <- 6 monthly series from FRED (Jan 2015 to Oct 2026)
│   └── other/               <- capacity shares, regional capacity, fab projects, policy dates, news sample
├── src/
│   ├── data_loader.py       <- loads and checks the data
│   ├── analysis.py          <- growth rates, time-series tests, forecast, scenarios
│   ├── text_classifier.py   <- news classifier (keyword rules, optional LLM)
│   └── charts.py            <- all figures
└── outputs/              <- created when you run the code
```

## What the code does

1. **Load and check** six monthly FRED series and five small source tables. It prints the date range of each series and flags gaps.
2. **Descriptive growth:** annual construction spending, year-to-date change, and growth rates before (2015 to 2021) and after (2021 to 2025).
3. **Interrupted time series:** a segmented regression on the log of each outcome (construction spending, chip production, chip jobs). It estimates the jump in level and the change in growth rate after September 2022, the first full month after the CHIPS Act was signed. Controls: nonresidential construction excluding manufacturing, and the 10-year Treasury yield. Standard errors are Newey-West with 12 lags.
   Robustness checks: a placebo break (August 2020, pre-CHIPS data only), an alternative break (January 2021, when CHIPS was first authorized), a 12-month lag, and a second break for the mid-2025 policy shift.
4. **Regional share and delays:** 2025 capacity by region (SEMI), planned vs. current start years for six major U.S. fabs (CRS), and three scenarios for U.S. share in 2030.
5. **Forecast:** ARIMA(1,1,1) with drift vs. a log-linear trend, both trained on 2015 to 2022 and scored on 2023 to 2025 (MAPE). The better model forecasts chip production to 2030.
6. **Text classification:** labels fab news items as award, delay, or progress, and scores the labels against hand labels (accuracy and Cohen's kappa).

## Optional extras

**Newer data.** To replace the bundled files with the latest FRED data (internet needed, no key):
```
python update_data.py
python run_all.py
```
If a download fails, the bundled file is kept.

**LLM labels for the news step.** Install the package and set your key, then run as usual:
```
pip install anthropic
```
Windows: `set ANTHROPIC_API_KEY=your-key`. Mac: `export ANTHROPIC_API_KEY=your-key`. Without a key, this step uses keyword rules only and says it skipped the LLM.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'statsmodels'` | Run step 3 again: `pip install -r requirements.txt` |
| `FileNotFoundError: Missing data file` | The `data/` folder must sit in the same folder as `run_all.py`. Re-unzip the project. |
| `python` is not recognized | Install Python and tick **Add Python to PATH**, or use `py run_all.py` on Windows |
| Charts don't open | They are saved as PNG files in `outputs/figures/`. Open them from there. |

## Data sources

- U.S. Census Bureau construction spending, Federal Reserve industrial production, and BLS employment, all via [FRED](https://fred.stlouisfed.org)
- SIA and BCG, [*Emerging Resilience in the Semiconductor Supply Chain*](https://www.semiconductors.org/wp-content/uploads/2024/05/Emerging-Resilience-in-the-Semiconductor-Supply-Chain_SIA-Summary.pdf) (May 2024)
- SEMI, [World Fab Forecast press release](https://www.semi.org/en/news-media-press-releases/semi-press-releases/global-semiconductor-fab-capacity-projected-to-expand-6%25-in-2024-and-7%25-in-2025-semi-reports) (June 18, 2024)
- Congressional Research Service, [R49031: Semiconductor Fabrication Facilities Funded by the CHIPS Act](https://www.everycrsreport.com/reports/R49031.html) (July 14, 2026)

No employer data or non-public information was used.
