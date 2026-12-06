# Data Sources

## Overview

Raw data come from WRDS (CRSP and Compustat), which requires a WRDS account.
As a replication benchmark we also use the portfolio data posted by the paper's
first author. No raw data are stored in the repository; everything under
`_data` is recreated by the pipeline.

## Datasets

| Dataset | Source | Frequency | Description |
|---------|--------|-----------|-------------|
| CRSP stock files (CIZ format) | WRDS | Monthly and daily | Returns, prices, shares, delisting returns |
| CRSP/Compustat fundamentals and link table | WRDS | Annual and quarterly | Accounting characteristics used to form anomalies |
| CRSP market and index returns | WRDS | Daily | Reconciliation target for data validation |
| Fama-French factors | Ken French's data library | Daily and monthly | Benchmarks for Table 4 alphas |
| Author anomaly portfolios | github.com/serhiykozak/SCS | Daily | Reference inputs for the Python port |

## Sample windows

- 50 anomaly portfolios: November 1973 to December 2017 in the paper.
- WRDS financial-ratio portfolios: September 1964 to December 2017 in the paper.
- The update extends both through the latest data available (`END_DATE` in
  `src/settings.py`).

## Data Pipeline

- `doit pull` fetches CRSP and Compustat from WRDS into `_data`.
- Cleaning code produces tidy data; analysis code is kept in separate files.
- Outputs (tables, figures, notebooks) are written to `_output`.
