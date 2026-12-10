# Dataframe: `p13:s2_replication_fig2b_data` - Replication: Figure 2b data


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T05:33:52+00:00" title="2026-12-10 05:33 UTC">2026-12-10</time></p>
```


One row per factor count. The raw and pc prefixes identify the portfolio and principal-component models. Each reports R², its standard error, and the kappa that maximizes cross-validated R². The SMB/HML score appears in ff_r2 at two factors. Lineage: written by doit task `ff25_warmup` from `p13:s0_raw_kozak_ff25_daily`, `p13:s0_raw_kozak_ff_factors_daily` (see the Data Lineage page).


## DataFrame Glimpse

```text
Rows: 25
Columns: 8
$ n_factors <i64> 1, 2, 3, 4, 5
$ raw_r2    <f64> 0.11876109806198536, 0.3825787811616646, 0.424267237374857, 0.41565173520445614, 0.41465673655635144
$ pc_r2     <f64> 0.4426699102423732, 0.44110311724620876, 0.436841808461158, 0.43710368262621446, 0.43657302462868847
$ raw_kappa <f64> 2.0, 1.8957770804573835, 1.110094615569623, 0.8961672880621947, 0.8051997525885237
$ pc_kappa  <f64> 0.42363409520648143, 0.3607968393128037, 0.307280175819327, 0.307280175819327, 0.2912673572985976
$ raw_se    <f64> 0.02397278881912128, 0.1876667818696502, 0.1718504605865025, 0.17399806467788045, 0.17580090961594483
$ pc_se     <f64> 0.1584734158893268, 0.15384946075211708, 0.15483883476019, 0.15436439927159848, 0.15436801310728
$ ff_r2     <f64> null, 0.4033369789065248, null, null, null


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `p13:s2_replication_fig2b_data`, of pipeline `p13`     |
| Where                          | `./_output/fig2b_sparsity.parquet`                                                                 |
| Content                        | `sha256:b663233405a2db217a610deb8846669370e8b714daae64c498d57d42a0ed56b2` · 6,320 bytes · 25 rows · 8 columns                                                               |
| Built by                       | `doit
` in `p13`                                 |
| Series                         | 8 columns documented                                             |



**Used by:** `p13:chart/s2_replication_fig2b`



## Dataframe Manifest

| Dataframe Name                 | Replication: Figure 2b data                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [s2_replication_fig2b_data](../p13/s2_replication_fig2b_data.md)                                       |
| Sources                        | Authors' posted portfolios                                          |
| Providers                      | Kozak, Nagel, and Santosh replication archive                                        |
| Provider Links                 | https://github.com/serhiykozak/SCS/tree/master/Data                                   |
| Tags                           | Replication, Figure 2                                             |
| Access Types                   | Public                                      |
| How is data pulled?            | uv run doit ff25_warmup                                                   |
| Dataframe Path                 | `./_output/fig2b_sparsity.parquet`                                                        |


**Linked Charts:**


- [p13:chart/s2_replication_fig2b](../../charts/p13.s2_replication_fig2b.md)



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

