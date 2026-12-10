# Dataframe: `p13:s2_replication_table_3a` - Replication: Table 3(a)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T06:44:32+00:00" title="2026-12-10 06:44 UTC">2026-12-10</time></p>
```


Compares estimated and published SDF coefficients for 1,375 independently constructed anomaly portfolios, including nonlinear terms and interactions. Lineage: written by doit task `replication_table_3:a` from `p13:s0_portfolio_anom50inter` (see the Data Lineage page).


## DataFrame Glimpse

```text
Rows: 11
Columns: 12
$ pc                          <i64> 1, 2, 18, 17, 19
$ paper_b                     <f64> -0.24, 0.27, 0.24, 0.24, -0.23
$ paper_abs_t                 <f64> 3.82, 3.22, 1.95, 1.95, 1.87
$ portfolio                   <str> 'PC1', 'PC2', 'PC18', 'PC17', 'PC19'
$ coefficient                 <f64> -0.2537481608701988, 0.266551629947827, -0.0075835494624948, 0.0631783885329074, 0.1355135866520949
$ se                          <f64> 0.064506255160015, 0.0862552868799478, 0.1252861454796405, 0.124358910304552, 0.125596158333975
$ t_stat                      <f64> -3.93369852645682, 3.0902642561356277, -0.0605298329951993, 0.5080326643115887, 1.0789628317432156
$ abs_t                       <f64> 3.93369852645682, 3.0902642561356277, 0.0605298329951993, 0.5080326643115887, 1.0789628317432156
$ coef_abs_error              <f64> 0.0137481608701988, 0.0034483700521728, 0.2324164505375051, 0.1768216114670925, 0.094486413347905
$ t_abs_error                 <f64> 0.1136985264568211, 0.1297357438643724, 1.8894701670048009, 1.4419673356884113, 0.7910371682567845
$ within_magnitude_tolerance <bool> True, True, False, False, False
$ in_top_11                  <bool> True, True, False, False, False


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `p13:s2_replication_table_3a`, of pipeline `p13`     |
| Where                          | `./_output/table_3a_comparison.parquet`                                                                 |
| Content                        | `sha256:5cbf530ccc5b855fc3e3d08fcfda6591a22201ebcac33eeb3408318bcbdb3fc4` · 8,083 bytes · 11 rows · 12 columns                                                               |
| Built by                       | `doit
` in `p13`                                 |
| Series                         | 12 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Replication: Table 3(a)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [s2_replication_table_3a](../p13/s2_replication_table_3a.md)                                       |
| Sources                        | CRSP, Compustat, Authors' posted portfolios                                          |
| Providers                      | WRDS, Journal of Financial Economics                                        |
| Provider Links                 | https://wrds-www.wharton.upenn.edu/                                   |
| Tags                           | Replication, Table 3                                             |
| Access Types                   | Subscription,Subscription,Public                                      |
| How is data pulled?            | uv run doit replication_table_3:a                                                   |
| Dataframe Path                 | `./_output/table_3a_comparison.parquet`                                                        |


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

