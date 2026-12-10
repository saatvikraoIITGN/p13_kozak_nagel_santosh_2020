# Dataframe: `p13:s2_replication_table_1a` - Replication: Table 1(a)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T06:37:51+00:00" title="2026-12-10 06:37 UTC">2026-12-10</time></p>
```


Built by `doit replication_table_1a` from `managed_portfolios_anom_d_50.csv`. Columns: paper_label, portfolio, coefficient_paper, coefficient_estimated, coefficient_abs_error, abs_t_paper, abs_t_estimated, abs_t_error, within_tolerance (REFERENCE tolerances in src/replication_tolerances.py, fixed before any result). Lineage: written by doit task `replication_table_1a` from `p13:s0_raw_kozak_anomalies_daily` (see the Data Lineage page).


## DataFrame Glimpse

```text
Rows: 11
Columns: 9
$ paper_label            <str> 'Industry rel. rev. (L.V.)', 'Ind. mom-reversals', 'Industry rel. reversals', 'Seasonality', 'Earnings surprises'
$ portfolio              <str> 'r_indrrevlv', 'r_indmomrev', 'r_indrrev', 'r_season', 'r_sue'
$ coefficient_paper      <f64> -0.88, 0.48, -0.43, 0.32, 0.32
$ coefficient_estimated  <f64> -0.878828654230788, 0.4842961428428025, -0.4252610758333683, 0.322150744599428, 0.3230070549201535
$ coefficient_abs_error  <f64> 0.0011713457692119622, 0.004296142842802497, 0.004738924166631686, 0.00215074459942799, 0.003007054920153518
$ abs_t_paper            <f64> 3.53, 1.94, 1.7, 1.29, 1.29
$ abs_t_estimated        <f64> 3.52715808254348, 1.9449207716839807, 1.7048692096087443, 1.2916248196892288, 1.2906307748029182
$ abs_t_error            <f64> 0.002841917456519294, 0.00492077168398075, 0.004869209608744374, 0.0016248196892287847, 0.000630774802918177
$ within_tolerance      <bool> True, True, True, True, True


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `p13:s2_replication_table_1a`, of pipeline `p13`     |
| Where                          | `./_output/table_1a_replication.parquet`                                                                 |
| Content                        | `sha256:a9545058b9cd2bd6c1bff48cae72a2b44e36c2b8843e0109ac74d53bd8ad6abf` · 6,843 bytes · 11 rows · 9 columns                                                               |
| Built by                       | `doit
` in `p13`                                 |
| Series                         | 9 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Replication: Table 1(a)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [s2_replication_table_1a](../p13/s2_replication_table_1a.md)                                       |
| Sources                        | Authors' posted portfolios                                          |
| Providers                      | Serhiy Kozak (GitHub), Journal of Financial Economics                                        |
| Provider Links                 | https://github.com/serhiykozak/SCS, https://doi.org/10.1016/j.jfineco.2019.06.008                                   |
| Tags                           | Replication, Table 1                                             |
| Access Types                   | Public                                      |
| How is data pulled?            | HTTPS download (src/pull_kozak_data.py); estimate in src/report_table_1a.py                                                   |
| Dataframe Path                 | `./_output/table_1a_replication.parquet`                                                        |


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

