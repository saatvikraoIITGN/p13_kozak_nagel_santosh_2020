# Dataframe: `p13:s0_data_inventory` - Data: inventory of all datasets


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T06:37:38+00:00" title="2026-12-10 06:37 UTC">2026-12-10</time></p>
```


The lineage of the whole pipeline in one table (columns: key, role, name, access, producing_task, script, upstream, source_tables, n_files, n_rows, n_columns, date_min, date_max, size_mb). Covers all datasets below; the full map is on the Data Lineage page.


## DataFrame Glimpse

```text
Rows: 28
Columns: 14
$ key            <str> 's0_raw_crsp_daily', 's0_raw_crsp_dsi', 's0_raw_crsp_monthly_ciz', 's0_raw_crsp_comp_link', 's0_raw_compustat_annual'
$ role           <str> 'raw', 'raw', 'raw', 'raw', 'raw'
$ name           <str> 'CRSP daily stock file (one file per year)', 'CRSP daily market index', 'CRSP monthly stock file', 'CRSP-Compustat link table', 'Compustat annual fundamentals'
$ access         <str> 'Subscription', 'Subscription', 'Subscription', 'Subscription', 'Subscription'
$ producing_task <str> 'pull:crsp_daily', 'pull:crsp_daily', 'pull:crsp_compustat', 'pull:crsp_compustat', 'pull:crsp_compustat'
$ script         <str> 'src/pull_CRSP_daily.py', 'src/pull_CRSP_daily.py', 'src/pull_CRSP_Compustat.py', 'src/pull_CRSP_Compustat.py', 'src/pull_CRSP_Compustat.py'
$ upstream       <str> '(pulled from the source)', '(pulled from the source)', '(pulled from the source)', '(pulled from the source)', '(pulled from the source)'
$ source_tables  <str> 'crsp.dsf_v2', 'crsp.dsi', 'crsp.msf_v2', 'crsp.ccmxpf_linktable', 'comp.funda'
$ n_files        <f64> 66.0, 1.0, 1.0, 1.0, 1.0
$ n_rows         <f64> 86033201.0, 16360.0, 4904234.0, 40884.0, 593260.0
$ n_columns      <f64> 10.0, 11.0, 17.0, 6.0, 18.0
$ date_min       <str> '', '1960-01-04', '', '', ''
$ date_max       <str> '', '2024-12-31', '', '', ''
$ size_mb        <f64> 2179.5, 1.2, 100.3, 0.8, 26.1


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `p13:s0_data_inventory`, of pipeline `p13`     |
| Where                          | `./_output/data_inventory.parquet`                                                                 |
| Content                        | `sha256:2498457f260991d02407c608316df4dd495f65fdc348f200de26b91f93e9efc6` · 11,501 bytes · 28 rows · 14 columns                                                               |
| Built by                       | `doit
` in `p13`                                 |
| Series                         | 14 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Data: inventory of all datasets                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [s0_data_inventory](../p13/s0_data_inventory.md)                                       |
| Sources                        | CRSP, Compustat, WRDS Financial Ratios, Fama-French factors, Authors' posted portfolios                                          |
| Providers                      | WRDS, Serhiy Kozak (GitHub)                                        |
| Provider Links                 | https://wrds-www.wharton.upenn.edu/, https://github.com/serhiykozak/SCS/tree/master/Data                                   |
| Tags                           | Data, Lineage                                             |
| Access Types                   | Subscription,Public                                      |
| How is data pulled?            | uv run python src/build_data_catalog.py (reads parquet footers, CSV headers and one date column)                                                   |
| Dataframe Path                 | `./_output/data_inventory.parquet`                                                        |


**Linked Charts:**

- None


## Pipeline Manifest

| Pipeline Name                   | P13 Shrinking the Cross-Section                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [p13](../../../index.md)              |
| Maintainer                      | Saatvik Rao               |
| Contributors                    | Saatvik Rao, Lena Nezamzadeh, Jake Schulgasser, Christo Ekimov |
| Repository                     | https://github.com/saatvikraoIITGN/p13_kozak_nagel_santosh_2020                  |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [p13:s0_clean_anomaly50_characteristics](../../dataframes/p13/s0_clean_anomaly50_characteristics.md)<br>  [p13:s0_clean_anomaly50_market_cap](../../dataframes/p13/s0_clean_anomaly50_market_cap.md)<br>  [p13:s0_clean_daily_anomaly_characteristics](../../dataframes/p13/s0_clean_daily_anomaly_characteristics.md)<br>  [p13:s0_clean_industry_anomaly_characteristics](../../dataframes/p13/s0_clean_industry_anomaly_characteristics.md)<br>  [p13:s0_clean_share_anomaly_characteristics](../../dataframes/p13/s0_clean_share_anomaly_characteristics.md)<br>  [p13:s0_clean_short_interest_characteristic](../../dataframes/p13/s0_clean_short_interest_characteristic.md)<br>  [p13:s0_data_inventory](../../dataframes/p13/s0_data_inventory.md)<br>  [p13:s0_portfolio_anom50](../../dataframes/p13/s0_portfolio_anom50.md)<br>  [p13:s0_portfolio_anom50inter](../../dataframes/p13/s0_portfolio_anom50inter.md)<br>  [p13:s0_portfolio_wfr80](../../dataframes/p13/s0_portfolio_wfr80.md)<br>  [p13:s0_portfolio_wfr80inter](../../dataframes/p13/s0_portfolio_wfr80inter.md)<br>  [p13:s0_raw_compustat_annual](../../dataframes/p13/s0_raw_compustat_annual.md)<br>  [p13:s0_raw_compustat_annual_anomalies](../../dataframes/p13/s0_raw_compustat_annual_anomalies.md)<br>  [p13:s0_raw_compustat_quarterly_anomalies](../../dataframes/p13/s0_raw_compustat_quarterly_anomalies.md)<br>  [p13:s0_raw_compustat_short_interest](../../dataframes/p13/s0_raw_compustat_short_interest.md)<br>  [p13:s0_raw_crsp_comp_link](../../dataframes/p13/s0_raw_crsp_comp_link.md)<br>  [p13:s0_raw_crsp_daily](../../dataframes/p13/s0_raw_crsp_daily.md)<br>  [p13:s0_raw_crsp_dsi](../../dataframes/p13/s0_raw_crsp_dsi.md)<br>  [p13:s0_raw_crsp_listing_dates](../../dataframes/p13/s0_raw_crsp_listing_dates.md)<br>  [p13:s0_raw_crsp_monthly_ciz](../../dataframes/p13/s0_raw_crsp_monthly_ciz.md)<br>  [p13:s0_raw_crsp_monthly_shares](../../dataframes/p13/s0_raw_crsp_monthly_shares.md)<br>  [p13:s0_raw_ff5_factors_daily](../../dataframes/p13/s0_raw_ff5_factors_daily.md)<br>  [p13:s0_raw_ff_factors_daily](../../dataframes/p13/s0_raw_ff_factors_daily.md)<br>  [p13:s0_raw_ff_factors_monthly](../../dataframes/p13/s0_raw_ff_factors_monthly.md)<br>  [p13:s0_raw_kozak_anomalies_daily](../../dataframes/p13/s0_raw_kozak_anomalies_daily.md)<br>  [p13:s0_raw_kozak_ff25_daily](../../dataframes/p13/s0_raw_kozak_ff25_daily.md)<br>  [p13:s0_raw_kozak_ff_factors_daily](../../dataframes/p13/s0_raw_kozak_ff_factors_daily.md)<br>  [p13:s0_raw_wfr](../../dataframes/p13/s0_raw_wfr.md)<br>  [p13:s1_validation_anomaly50](../../dataframes/p13/s1_validation_anomaly50.md)<br>  [p13:s2_replication_fig2a_data](../../dataframes/p13/s2_replication_fig2a_data.md)<br>  [p13:s2_replication_fig2b_data](../../dataframes/p13/s2_replication_fig2b_data.md)<br>  [p13:s2_replication_table_1a](../../dataframes/p13/s2_replication_table_1a.md)<br>  [p13:s2_replication_table_3a](../../dataframes/p13/s2_replication_table_3a.md)<br>  [p13:s2_replication_table_3b](../../dataframes/p13/s2_replication_table_3b.md)<br>  [p13:s2_replication_table_4_row2_wfr](../../dataframes/p13/s2_replication_table_4_row2_wfr.md)<br>  [p13:s2_replication_table_4_row3_interactions](../../dataframes/p13/s2_replication_table_4_row3_interactions.md)<br>  [p13:s3_update_shrinkage_path](../../dataframes/p13/s3_update_shrinkage_path.md)<br>  [p13:s3_update_table_3a](../../dataframes/p13/s3_update_table_3a.md)<br>  [p13:s3_update_table_3b](../../dataframes/p13/s3_update_table_3b.md)<br>  [p13:s4_extension_kappa_path](../../dataframes/p13/s4_extension_kappa_path.md)<br>  [p13:s4_extension_metrics](../../dataframes/p13/s4_extension_metrics.md)<br>  [p13:s5_robustness_portfolio_set](../../dataframes/p13/s5_robustness_portfolio_set.md)<br>  [p13:s5_robustness_variants](../../dataframes/p13/s5_robustness_variants.md)<br>  |


**Build Commands:**
```
doit

```

