# Dataframe: `saatvikraoiitgn/p13_kozak_nagel_santosh_2020:table_1a_replication` - Table 1(a) replication


```{raw} html
<p class="cb-freshness">Data updated <time class="cb-relative-time" datetime="2026-12-09T07:23:43+00:00" title="2026-12-09 07:23 UTC">2026-12-09</time></p>
```


Built by `doit replication_table_1a` from `managed_portfolios_anom_d_50.csv`. Columns: paper_label, portfolio, coefficient_paper, coefficient_estimated, coefficient_abs_error, abs_t_paper, abs_t_estimated, abs_t_error, within_tolerance (REFERENCE tolerances in src/replication_tolerances.py, fixed before any result).


## DataFrame Glimpse

```text
Rows: 11
Columns: 9
$ paper_label            <str> 'Industry rel. rev. (L.V.)', 'Ind. mom-reversals', 'Industry rel. reversals', 'Seasonality', 'Earnings surprises'
$ portfolio              <str> 'r_indrrevlv', 'r_indmomrev', 'r_indrrev', 'r_season', 'r_sue'
$ coefficient_paper      <f64> -0.88, 0.48, -0.43, 0.32, 0.32
$ coefficient_estimated  <f64> -0.878828654230788, 0.4842961428428028, -0.4252610758333683, 0.322150744599428, 0.3230070549201534
$ coefficient_abs_error  <f64> 0.0011713457692120732, 0.00429614284280283, 0.004738924166631686, 0.00215074459942799, 0.003007054920153407
$ abs_t_paper            <f64> 3.53, 1.94, 1.7, 1.29, 1.29
$ abs_t_estimated        <f64> 3.52715808254348, 1.944920771683982, 1.7048692096087443, 1.2916248196892288, 1.2906307748029178
$ abs_t_error            <f64> 0.002841917456519738, 0.004920771683982084, 0.004869209608744374, 0.0016248196892287847, 0.000630774802917733
$ within_tolerance      <bool> True, True, True, True, True


```



## Provenance



What this is, where it is, what made it and from what, as `index.json` records it.

| | |
|--------------------------------|--------------------------------------------------------------------------------------|
| What                           | Dataframe `saatvikraoiitgn/p13_kozak_nagel_santosh_2020:table_1a_replication`, of pipeline `saatvikraoiitgn/p13_kozak_nagel_santosh_2020`     |
| Where                          | `./_output/table_1a_replication.parquet`                                                                 |
| Content                        | `sha256:25b160628388fa27953567d40d59e2092abcdb6559541f48b4f75b90b1275b54` · 6,843 bytes · 11 rows · 9 columns                                                               |
| Built by                       | `doit
` in `saatvikraoiitgn/p13_kozak_nagel_santosh_2020`                                 |
| Series                         | 9 columns documented                                             |





## Dataframe Manifest

| Dataframe Name                 | Table 1(a) replication                                                          |
|--------------------------------|--------------------------------------------------------------------------------------|
| Dataframe ID                   | [table_1a_replication](../saatvikraoiitgn--p13_kozak_nagel_santosh_2020/table_1a_replication.md)                                       |
| Sources                        | Kozak, Nagel, and Santosh (2020) posted data (github.com/serhiykozak/SCS), Kozak, Nagel, and Santosh (2020), Table 1(a)                                          |
| Providers                      | Serhiy Kozak (GitHub), Journal of Financial Economics                                        |
| Provider Links                 | https://github.com/serhiykozak/SCS, https://doi.org/10.1016/j.jfineco.2019.06.008                                   |
| Tags                           | Replication, Table 1                                             |
| Access Types                   | Public,Public                                      |
| How is data pulled?            | HTTPS download (src/pull_kozak_data.py); estimate in src/report_table_1a.py                                                   |
| Dataframe Path                 | `./_output/table_1a_replication.parquet`                                                        |


**Linked Charts:**

- None


## Pipeline Manifest

| Pipeline Name                   | P13 Shrinking the Cross-Section                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [saatvikraoiitgn/p13_kozak_nagel_santosh_2020](../../../index.md)              |
| Maintainer                      | Saatvik Rao               |
| Contributors                    | Saatvik Rao, Lena Nezamzadeh, Jake Schulgasser, cekimov |
| Repository                     | https://github.com/saatvikraoIITGN/p13_kozak_nagel_santosh_2020                  |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [saatvikraoiitgn/p13_kozak_nagel_santosh_2020:table_1a_replication](../../dataframes/saatvikraoiitgn--p13_kozak_nagel_santosh_2020/table_1a_replication.md)<br>  |


**Build Commands:**
```
doit

```

