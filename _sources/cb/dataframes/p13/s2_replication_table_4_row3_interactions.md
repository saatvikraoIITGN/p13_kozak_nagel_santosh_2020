# Dataframe: `p13:s2_replication_table_4_row3_interactions` - Replication: Table 4, interaction row


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T06:44:31+00:00" title="2026-12-10 06:44 UTC">2026-12-10</time></p>
```


Reports annualized out-of-sample alpha and standard errors for the 1,375 anomaly portfolios across the four benchmark models. Lineage: written by doit task `replication_table_4_own:anom50inter` from `p13:s0_portfolio_anom50inter` (see the Data Lineage page).


## DataFrame Glimpse

```text
Rows: 4
Columns: 8
$ benchmark              <str> 'CAPM', 'FF 6-factor', 'Char.-sparse', 'PC-sparse'
$ alpha_paper            <f64> 25.0, 22.79, 21.68, 12.41
$ alpha_ours             <f64> 22.16577958888923, 16.71896580762759, 19.591450160679987, 10.707840481221366
$ se_paper               <f64> 5.26, 5.18, 5.03, 3.26
$ se_ours                <f64> 5.260333387649347, 4.673810437099156, 4.84153602736814, 3.64440912733456
$ alpha_gap_in_paper_se  <f64> 0.5388251732149754, 1.1720143228518165, 0.415218655928432, 0.5221348217112375
$ se_rel_gap             <f64> 6.33816823853994e-05, 0.0977199928380008, 0.037467986606732, 0.1179169102253254
$ passed                <bool> True, False, True, True


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `p13:s2_replication_table_4_row3_interactions`, of pipeline `p13`     |
| Where                          | `./_output/table_4_anom50inter.parquet`                                                                 |
| Content                        | `sha256:47310c172b8ff4ca22d100cbfed39ba6b99ed09019f4c293f5dac1705521104d` · 5,363 bytes · 4 rows · 8 columns                                                               |
| Built by                       | `doit
` in `p13`                                 |
| Series                         | 8 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Replication: Table 4, interaction row                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [s2_replication_table_4_row3_interactions](../p13/s2_replication_table_4_row3_interactions.md)                                       |
| Sources                        | CRSP, Compustat, Authors' posted portfolios                                          |
| Providers                      | WRDS, Journal of Financial Economics                                        |
| Provider Links                 | https://wrds-www.wharton.upenn.edu/                                   |
| Tags                           | Replication, Table 4                                             |
| Access Types                   | Subscription,Subscription,Public                                      |
| How is data pulled?            | uv run doit replication_table_4_own:anom50inter                                                   |
| Dataframe Path                 | `./_output/table_4_anom50inter.parquet`                                                        |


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

