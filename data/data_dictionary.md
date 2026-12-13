# Data dictionary

All files are public data. FRED files were downloaded from fred.stlouisfed.org on December 3, 2026.

## data/fred/ (monthly, January 2015 to latest)

Each file has two columns: `observation_date` (first day of the month) and the series ID.

| File | Name in code | What it measures | Units | Adjusted? | Source |
|---|---|---|---|---|---|
| TLMFGCON.csv | constr_mfg_nsa | Construction spending on all U.S. manufacturing plants | $ millions per month | No | U.S. Census Bureau via FRED |
| TLMFGCONS.csv | constr_mfg_saar | Same series, seasonally adjusted | $ millions, annual rate | Yes | U.S. Census Bureau via FRED |
| TLNRESCONS.csv | constr_nonres_saar | All nonresidential construction | $ millions, annual rate | Yes | U.S. Census Bureau via FRED |
| IPG3344S.csv | ip_semis | Industrial production: semiconductors and other electronic components (NAICS 3344) | Index, 2022 = 100 | Yes | Federal Reserve via FRED |
| CES3133440001.csv | jobs_semis | All employees, semiconductor and other electronic component manufacturing (NAICS 3344) | Thousands | Yes | BLS via FRED |
| GS10.csv | treasury_10y | 10-year Treasury yield (interest rate control) | Percent | No | Federal Reserve via FRED |

Derived in code: `constr_nonres_ex_mfg_saar` = TLNRESCONS minus TLMFGCONS. It is the control for the wider construction economy, with manufacturing removed so the control does not contain the outcome.

## data/other/

| File | Columns | Notes | Source |
|---|---|---|---|
| us_capacity_share.csv | year, us_share_pct, type, source | U.S. share of global fab capacity: 1990, 2020, 2022 actual; 2032 two projections | SIA/BCG, *Emerging Resilience in the Semiconductor Supply Chain*, May 2024 |
| regional_capacity_semi.csv | region, capacity_2025_mwpm, growth_2025_pct, source | 2025 capacity by region in million wafers per month (200mm equivalent) and 2025 growth rate. 2024 values in the analysis are derived from these growth rates. | SEMI World Fab Forecast press release, June 18, 2024 |
| us_fab_projects_crs.csv | company, project, state, chips_award_musd, original_production_year, current_expected_production_year, delay_announced, status_note, source | The six major U.S. fab projects with schedule information in the report | CRS report R49031, July 14, 2026 |
| policy_events.csv | date, event, source | Policy dates used as test breaks and chart markers | Public record and cited news |
| fab_news_sample.csv | date, company, text, hand_label | 24 short event summaries written from CRS R49031 and public announcements, labeled award, delay, or progress. Dates are accurate to the month. | Demonstration set for the classifier |

## Known limits
- Census construction covers all manufacturing (including EV battery and other plants), not chips only. The chip-specific Census subcategory is not on FRED.
- NAICS 3344 jobs and output include other electronic components, not only semiconductors (NAICS 334413).
- "Americas" in SEMI data includes Canada and Latin America; the U.S. is most of it.
