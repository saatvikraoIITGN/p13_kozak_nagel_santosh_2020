# Data Lineage

Which input produces which dataset, from the raw pulls to the exhibits. The lists below are generated from `src/data_lineage.py`, which `src/test_data_lineage.py` checks against the task graph in `dodo.py`.

**Licensing.** Datasets from WRDS (CRSP, Compustat, Wharton Financial Ratios and the WRDS copy of the Fama-French library) are licensed and are not published, in this repository or on this site. ChartBook shows the first rows of any registered file, so each licensed dataset is registered through a *data dictionary*: a small table of its column names and types, with no values. Row counts, date ranges and sizes are in the dataframe **Data: inventory of all datasets**. Own-build portfolios are built from licensed data and are handled the same way. The authors' posted portfolios are public and are described the same way for uniformity.

Reading the keys: `s0_raw_*` are pulled from a source and not changed; `s0_clean_*` are cleaned characteristics built from them; `s0_portfolio_*` are the own-build portfolio returns. Exhibit keys start with `s1_` (validation) to `s5_` (robustness).

## Datasets

### Raw pulls

- `s0_raw_crsp_daily`: CRSP daily stock file (one file per year) (CRSP, subscription). Doit task `pull:crsp_daily`. Built from: pulled from the source.
- `s0_raw_crsp_dsi`: CRSP daily market index (CRSP, subscription). Doit task `pull:crsp_daily`. Built from: pulled from the source.
- `s0_raw_crsp_monthly_ciz`: CRSP monthly stock file (CRSP, subscription). Doit task `pull:crsp_compustat`. Built from: pulled from the source.
- `s0_raw_crsp_comp_link`: CRSP-Compustat link table (CRSP, subscription). Doit task `pull:crsp_compustat`. Built from: pulled from the source.
- `s0_raw_compustat_annual`: Compustat annual fundamentals (Compustat, subscription). Doit task `pull:crsp_compustat`. Built from: pulled from the source.
- `s0_raw_ff_factors_monthly`: Fama-French factors, monthly (WRDS copy) (Fama-French factors, subscription). Doit task `pull:crsp_compustat`. Built from: pulled from the source.
- `s0_raw_ff_factors_daily`: Fama-French factors, daily (WRDS copy) (Fama-French factors, subscription). Doit task `pull_ff_daily`. Built from: pulled from the source.
- `s0_raw_ff5_factors_daily`: Fama-French five factors, daily (WRDS copy) (Fama-French factors, subscription). Doit task `pull_ff_daily`. Built from: pulled from the source.
- `s0_raw_compustat_annual_anomalies`: Compustat annual items for the anomalies (Compustat, subscription). Doit task `pull:compustat_anomalies`. Built from: pulled from the source.
- `s0_raw_compustat_quarterly_anomalies`: Compustat quarterly items for the anomalies (Compustat, subscription). Doit task `pull:compustat_anomalies`. Built from: pulled from the source.
- `s0_raw_crsp_listing_dates`: CRSP listing dates (CRSP, subscription). Doit task `pull:crsp_listing`. Built from: pulled from the source.
- `s0_raw_crsp_monthly_shares`: CRSP monthly shares outstanding (CRSP, subscription). Doit task `pull:crsp_listing`. Built from: pulled from the source.
- `s0_raw_compustat_short_interest`: Compustat short interest (Compustat, subscription). Doit task `pull_anomaly_inputs:short_interest`. Built from: pulled from the source.
- `s0_raw_wfr`: WRDS Financial Ratios by year (WRDS Financial Ratios, subscription). Doit task `pull_wfr_inputs`. Built from: pulled from the source.
- `s0_raw_kozak_anomalies_daily`: Authors' 50 anomaly portfolios, daily (Authors' posted portfolios, public). Doit task `pull:kozak`. Built from: pulled from the source.
- `s0_raw_kozak_ff25_daily`: Fama-French 25 portfolios, daily (Authors' posted portfolios, public). Doit task `pull:kozak`. Built from: pulled from the source.
- `s0_raw_kozak_ff_factors_daily`: Fama-French three factors, daily (Authors' posted portfolios, public). Doit task `pull:kozak`. Built from: pulled from the source.
- `s0_raw_siccodes49`: Fama-French 49 industry definitions (Fama-French factors, public). Doit task `pull_industry_mapping`. Built from: pulled from the source.

### Cleaned characteristics

- `s0_clean_daily_anomaly_characteristics`: Daily-return anomaly characteristics (CRSP, subscription). Doit task `anomaly_caches:daily`. Built from: `s0_raw_crsp_daily`, `s0_raw_crsp_dsi`, `s0_raw_ff_factors_daily`.
- `s0_clean_share_anomaly_characteristics`: Share-based anomaly characteristics (CRSP, subscription). Doit task `anomaly_caches:shares`. Built from: `s0_raw_crsp_listing_dates`, `s0_raw_crsp_monthly_shares`.
- `s0_clean_industry_anomaly_characteristics`: Industry anomaly characteristics (CRSP, subscription). Doit task `anomaly_caches:industry`. Built from: `s0_raw_crsp_daily`, `s0_raw_siccodes49`, `s0_clean_daily_anomaly_characteristics`.
- `s0_clean_short_interest_characteristic`: Short-interest characteristic (Compustat, subscription). Doit task `anomaly_caches:short_interest`. Built from: `s0_raw_crsp_monthly_shares`, `s0_raw_compustat_short_interest`.
- `s0_clean_anomaly50_characteristics`: Characteristics of the 50 anomalies (CRSP, subscription). Doit task `anomaly50_characteristics`. Built from: `s0_raw_crsp_comp_link`, `s0_raw_crsp_daily`, `s0_raw_compustat_annual_anomalies`, `s0_raw_compustat_quarterly_anomalies`, `s0_clean_daily_anomaly_characteristics`, `s0_clean_industry_anomaly_characteristics`, `s0_clean_share_anomaly_characteristics`, `s0_clean_short_interest_characteristic`.
- `s0_clean_anomaly50_market_cap`: Market capitalization for portfolio weights (CRSP, subscription). Doit task `anomaly50_characteristics`. Built from: `s0_raw_crsp_comp_link`, `s0_raw_crsp_daily`, `s0_raw_compustat_annual_anomalies`, `s0_raw_compustat_quarterly_anomalies`, `s0_clean_daily_anomaly_characteristics`, `s0_clean_industry_anomaly_characteristics`, `s0_clean_share_anomaly_characteristics`, `s0_clean_short_interest_characteristic`.

### Own-build portfolios

- `s0_portfolio_anom50inter`: Own build: 1,375 anomaly and interaction portfolios, daily (CRSP, subscription). Doit task `table3_portfolios:a`. Built from: `s0_raw_crsp_daily`, `s0_raw_ff_factors_daily`, `s0_clean_anomaly50_characteristics`, `s0_clean_anomaly50_market_cap`.
- `s0_portfolio_wfr80inter`: Own build: financial-ratio interaction portfolios, daily (WRDS Financial Ratios, subscription). Doit task `table3_portfolios:b`. Built from: `s0_raw_crsp_daily`, `s0_raw_ff_factors_daily`, `s0_raw_wfr`.
- `s0_portfolio_anom50`: Own build: 50 anomaly portfolios, daily (CRSP, subscription). Doit task `extract_base_portfolios:anom50`. Built from: `s0_portfolio_anom50inter`.
- `s0_portfolio_wfr80`: Own build: financial-ratio portfolios, daily (WRDS Financial Ratios, subscription). Doit task `extract_base_portfolios:wfr80`. Built from: `s0_portfolio_wfr80inter`.


## Exhibits and the datasets they come from

| Exhibit key | Doit task | Built from |
|---|---|---|
| `s1_validation_anomaly50` | `validate_anomaly50` | `s0_portfolio_anom50`, `s0_raw_kozak_anomalies_daily` |
| `s2_replication_fig2a_data` | `ff25_warmup` | `s0_raw_kozak_ff25_daily`, `s0_raw_kozak_ff_factors_daily` |
| `s2_replication_fig2b_data` | `ff25_warmup` | `s0_raw_kozak_ff25_daily`, `s0_raw_kozak_ff_factors_daily` |
| `s2_replication_table_1a` | `replication_table_1a` | `s0_raw_kozak_anomalies_daily` |
| `s2_replication_table_3a` | `replication_table_3:a` | `s0_portfolio_anom50inter` |
| `s2_replication_table_3b` | `replication_table_3:b` | `s0_portfolio_wfr80inter` |
| `s2_replication_table_4_row2_wfr` | `replication_table_4_own:wfr80` | `s0_portfolio_wfr80` |
| `s2_replication_table_4_row3_interactions` | `replication_table_4_own:anom50inter` | `s0_portfolio_anom50inter` |
| `s3_update_table_3a` | `update_table_3_and_path:table3a` | `s0_portfolio_anom50inter` |
| `s3_update_table_3b` | `update_table_3_and_path:table3b` | `s0_portfolio_wfr80inter` |
| `s3_update_shrinkage_path` | `update_table_3_and_path:path` | `s0_portfolio_anom50` |
| `s4_extension_metrics` | `extension_outputs` | `s0_portfolio_anom50` |
| `s4_extension_kappa_path` | `extension_outputs` | `s0_portfolio_anom50` |
| `s5_robustness_portfolio_set` | `extension_outputs` | `s0_portfolio_anom50` |
| `s5_robustness_variants` | `extension_robustness` | `s0_portfolio_anom50` |

Exhibits contain aggregate results (coefficients, correlations, out-of-sample statistics), not CRSP or Compustat records.

## Rebuilding the data dictionaries

```bash
uv run python src/build_data_catalog.py   # reads schemas only; writes _output/catalog_*.parquet
```
