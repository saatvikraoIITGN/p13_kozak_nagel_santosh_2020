# Dataframe: `p13:s2_replication_table_3b` - Replication: Table 3(b)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T06:44:32+00:00" title="2026-12-10 06:44 UTC">2026-12-10</time></p>
```


Compares estimated and published SDF coefficients for 3,400 portfolios constructed from 80 financial characteristics. Lineage: written by doit task `replication_table_3:b` from `p13:s0_portfolio_wfr80inter` (see the Data Lineage page).


## DataFrame Glimpse

```text
Rows: 11
Columns: 12
$ pc                          <i64> 1, 5, 2, 21, 6
$ paper_b                     <f64> -0.11, -0.14, -0.08, -0.13, 0.11
$ paper_abs_t                 <f64> 2.89, 1.97, 1.49, 1.46, 1.39
$ portfolio                   <str> 'PC1', 'PC5', 'PC2', 'PC21', 'PC6'
$ coefficient                 <f64> 0.0911678064609479, -0.10935096304519, 0.0671950017017859, 0.0841666947878701, 0.0884783423616404
$ se                          <f64> 0.037273704632853, 0.066142008492842, 0.0507813838958068, 0.0770257000842334, 0.0689425117646329
$ t_stat                      <f64> 2.4459014031192563, -1.65327551335282, 1.3232211599364163, 1.092709247638483, 1.2833640680760523
$ abs_t                       <f64> 2.4459014031192563, 1.65327551335282, 1.3232211599364163, 1.092709247638483, 1.2833640680760523
$ coef_abs_error              <f64> 0.018832193539052, 0.0306490369548099, 0.012804998298214, 0.0458333052121298, 0.0215216576383595
$ t_abs_error                 <f64> 0.4440985968807438, 0.3167244866471794, 0.1667788400635836, 0.367290752361517, 0.1066359319239476
$ within_magnitude_tolerance <bool> True, True, True, True, True
$ in_top_11                  <bool> True, True, True, True, True


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `p13:s2_replication_table_3b`, of pipeline `p13`     |
| Where                          | `./_output/table_3b_comparison.parquet`                                                                 |
| Content                        | `sha256:3f30f3245e9f27e564c2111ea44c0428dd2e19e25904e00abf359d9ce0157435` · 8,087 bytes · 11 rows · 12 columns                                                               |
| Built by                       | `doit
` in `p13`                                 |
| Series                         | 12 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Replication: Table 3(b)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [s2_replication_table_3b](../p13/s2_replication_table_3b.md)                                       |
| Sources                        | WRDS Financial Ratios, CRSP, Authors' posted portfolios                                          |
| Providers                      | WRDS, Journal of Financial Economics                                        |
| Provider Links                 | https://wrds-www.wharton.upenn.edu/                                   |
| Tags                           | Replication, Table 3                                             |
| Access Types                   | Subscription,Subscription,Public                                      |
| How is data pulled?            | uv run doit replication_table_3:b                                                   |
| Dataframe Path                 | `./_output/table_3b_comparison.parquet`                                                        |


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

