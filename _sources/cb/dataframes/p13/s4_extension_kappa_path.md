# Dataframe: `p13:s4_extension_kappa_path` - Extension: monthly kappa (data)


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-10T06:37:45+00:00" title="2026-12-10 06:37 UTC">2026-12-10</time></p>
```


Built by `doit extension_outputs`. The rolling arm re-chooses kappa by 3-fold contiguous cross-validation on data before each month; the fixed arm uses the kappa chosen on data through 2014-12-31. Lineage: written by doit task `extension_outputs` from `p13:s0_portfolio_anom50` (see the Data Lineage page).


## DataFrame Glimpse

```text
Rows: 132
Columns: 9
$ start             <datetime[ns]> 2015-01-02 00:00:00, 2015-02-02 00:00:00, 2015-03-02 00:00:00, 2015-04-01 00:00:00, 2015-05-01 00:00:00
$ n_train                    <i64> 10386, 10406, 10425, 10447, 10468
$ n_test                     <i64> 20, 19, 22, 21, 20
$ rolling_kappa              <f64> 0.3329958947616904, 0.3329958947616904, 0.2828966266355465, 0.2828966266355465, 0.30692574885722385
$ rolling_gamma              <f64> 0.0011036975377084555, 0.00110099405681751, 0.0015220069550996246, 0.0015174611022740466, 0.0012851972741480483
$ fixed_kappa_kappa          <f64> 0.3329958947616904, 0.3329958947616904, 0.3329958947616904, 0.3329958947616904, 0.3329958947616904
$ fixed_kappa_gamma          <f64> 0.0011036975377084555, 0.00110099405681751, 0.0010984857202393772, 0.001095204819059211, 0.0010918392062396992
$ fixed_gamma_kappa          <f64> 0.3329958947616904, 0.332587811945641, 0.33220873729783973, 0.3317122542379568, 0.3312021788555304
$ fixed_gamma_gamma          <f64> 0.0011036975377084555, 0.0011036975377084555, 0.0011036975377084555, 0.0011036975377084555, 0.0011036975377084555


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `p13:s4_extension_kappa_path`, of pipeline `p13`     |
| Where                          | `./_output/extension_kappa_path.parquet`                                                                 |
| Content                        | `sha256:f2e309871238fab40924f8bed9212f0f947afff6397bdec54b1d58f73465d09f` · 11,743 bytes · 132 rows · 9 columns                                                               |
| Built by                       | `doit
` in `p13`                                 |
| Series                         | 8 columns documented                                             |



**Used by:** `p13:chart/s4_extension_kappa_path`



## Dataframe Manifest

| Dataframe Name                 | Extension: monthly kappa (data)                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [s4_extension_kappa_path](../p13/s4_extension_kappa_path.md)                                       |
| Sources                        | CRSP, Compustat, Fama-French factors                                          |
| Providers                      | Wharton Research Data Services                                        |
| Provider Links                 | https://wrds-www.wharton.upenn.edu/                                   |
| Tags                           | Extension, Walk-Forward                                             |
| Access Types                   | Subscription,Subscription,Subscription                                      |
| How is data pulled?            | src/extension_outputs.py (walk_forward.py engine)                                                   |
| Data available up to (min)     | 2025-12-01 00:00:00                                                             |
| Data available up to (max)     | 2025-12-01 00:00:00                                                             |
| Dataframe Path                 | `./_output/extension_kappa_path.parquet`                                                        |


**Linked Charts:**


- [p13:chart/s4_extension_kappa_path](../../charts/p13.s4_extension_kappa_path.md)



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

