"""Data lineage of the project: every raw, cleaned and own-build dataset in `_data/`.

One record per dataset: where it comes from, which doit task writes it, which
script that task runs, and which other datasets it is built from. The records
drive three things, so that they cannot drift apart:

* the generated ChartBook registrations in `chartbook.toml`
  (`src/build_data_catalog.py --write-toml`);
* the generated page `docs_src/site/data_lineage.md`;
* `src/test_data_lineage.py`, which checks the upstream lists against the
  `file_dep` and `targets` of the tasks in `dodo.py`.

Licensing: datasets from WRDS (CRSP, Compustat, Wharton Financial Ratios, the
WRDS copy of the Fama-French library) are licensed and are never published.
ChartBook shows the first rows of any registered file, so those datasets are
registered through a metadata-only table (`_output/catalog_<id>.parquet`) that
lists column names, types, row counts and date range, and no values.
"""

from __future__ import annotations

from dataclasses import dataclass

WRDS_LINK = "https://wrds-www.wharton.upenn.edu/"
SCS_LINK = "https://github.com/serhiykozak/SCS/tree/master/Data"

RESTRICTED = (
    "Licensed through the WRDS subscription of the University of Chicago. The "
    "data are not in the repository and are not published; this page lists "
    "the schema only."
)
OWN_BUILD_RESTRICTION = (
    "Built by this project from licensed WRDS data. Because it can be traced "
    "back to CRSP and Compustat records, it is not published; this page lists "
    "the schema only."
)
PUBLIC = "Public: posted by the authors of the paper; free to download."


@dataclass(frozen=True)
class Dataset:
    id: str  # suffix of the ChartBook key, `s0_<role>_<id>`
    role: str  # raw | clean | portfolio
    name: str
    path: str  # relative to the project root; a folder means "all files in it"
    task: str  # doit task that writes it
    script: str  # script or function that task runs
    source: str  # CRSP | Compustat | ...
    access: str  # Subscription | Public
    description: str
    upstream: tuple[str, ...] = ()
    wrds_tables: str = ""
    date_col: str = ""
    registered: bool = True  # False: described here but not a registrable table
    is_dir: bool = False  # True: `path` is a folder of files (one per year), not a single file

    @property
    def key(self) -> str:
        return f"s0_{self.role}_{self.id}"

    @property
    def restricted(self) -> bool:
        return self.access != "Public"

    @property
    def catalog_name(self) -> str:
        return f"catalog_{self.role}_{self.id}.parquet"


ROLE_LABEL = {"raw": "Raw", "clean": "Clean", "portfolio": "Portfolios"}

DATASETS: tuple[Dataset, ...] = (
    # ---- raw, WRDS ---------------------------------------------------------
    Dataset("crsp_daily", "raw", "CRSP daily stock file (one file per year)", "_data/CRSP_daily",
            "pull:crsp_daily", "src/pull_CRSP_daily.py", "CRSP", "Subscription",
            "Daily returns, prices, shares and exchange codes of US common stocks, 1960 to 2025.",
            wrds_tables="crsp.dsf_v2", date_col="date", is_dir=True),
    Dataset("crsp_dsi", "raw", "CRSP daily market index", "_data/CRSP_dsi.parquet",
            "pull:crsp_daily", "src/pull_CRSP_daily.py", "CRSP", "Subscription",
            "Daily value- and equal-weighted market returns. It ends on 2024-12-31 (issue #39).",
            wrds_tables="crsp.dsi", date_col="date"),
    Dataset("crsp_monthly_ciz", "raw", "CRSP monthly stock file", "_data/CRSP_stock_ciz.parquet",
            "pull:crsp_compustat", "src/pull_CRSP_Compustat.py", "CRSP", "Subscription",
            "Monthly stock returns and prices from the CRSP 2.0 (CIZ) format.",
            wrds_tables="crsp.msf_v2"),
    Dataset("crsp_comp_link", "raw", "CRSP-Compustat link table", "_data/CRSP_Comp_Link_Table.parquet",
            "pull:crsp_compustat", "src/pull_CRSP_Compustat.py", "CRSP", "Subscription",
            "Links between CRSP permnos and Compustat gvkeys, with link dates.",
            wrds_tables="crsp.ccmxpf_linktable"),
    Dataset("compustat_annual", "raw", "Compustat annual fundamentals", "_data/Compustat.parquet",
            "pull:crsp_compustat", "src/pull_CRSP_Compustat.py", "Compustat", "Subscription",
            "Annual balance-sheet and income-statement items.",
            wrds_tables="comp.funda"),
    Dataset("ff_factors_monthly", "raw", "Fama-French factors, monthly (WRDS copy)", "_data/FF_FACTORS.parquet",
            "pull:crsp_compustat", "src/pull_CRSP_Compustat.py", "Fama-French factors", "Subscription",
            "Monthly Fama-French factors as served by WRDS.",
            wrds_tables="ff library"),
    Dataset("ff_factors_daily", "raw", "Fama-French factors, daily (WRDS copy)", "_data/FF_factors_daily.parquet",
            "pull_ff_daily", "src/pull_ff_daily.py", "Fama-French factors", "Subscription",
            "Daily market, size and value factors and the risk-free rate.",
            wrds_tables="ff.factors_daily", date_col="date"),
    Dataset("ff5_factors_daily", "raw", "Fama-French five factors, daily (WRDS copy)", "_data/FF5_factors_daily.parquet",
            "pull_ff_daily", "src/pull_ff_daily.py", "Fama-French factors", "Subscription",
            "Daily five-factor returns (market, size, value, profitability, investment).",
            wrds_tables="ff.fivefactors_daily", date_col="date"),
    Dataset("compustat_annual_anomalies", "raw", "Compustat annual items for the anomalies",
            "_data/Compustat_annual_anomalies.parquet",
            "pull:compustat_anomalies", "src/pull_compustat_anomalies.py", "Compustat", "Subscription",
            "Annual items used by the accounting-based anomalies.", wrds_tables="comp.funda"),
    Dataset("compustat_quarterly_anomalies", "raw", "Compustat quarterly items for the anomalies",
            "_data/Compustat_quarterly_anomalies.parquet",
            "pull:compustat_anomalies", "src/pull_compustat_anomalies.py", "Compustat", "Subscription",
            "Quarterly items used by the earnings-based anomalies.", wrds_tables="comp.fundq"),
    Dataset("crsp_listing_dates", "raw", "CRSP listing dates", "_data/CRSP_listing_dates.parquet",
            "pull:crsp_listing", "src/pull_crsp_supplemental.py", "CRSP", "Subscription",
            "First listing date of each stock, for the age-based anomalies.", wrds_tables="crsp.stocknames"),
    Dataset("crsp_monthly_shares", "raw", "CRSP monthly shares outstanding", "_data/CRSP_monthly_shares.parquet",
            "pull:crsp_listing", "src/pull_crsp_supplemental.py", "CRSP", "Subscription",
            "Month-end shares outstanding, for the share-issuance anomalies.", wrds_tables="crsp.msf_v2"),
    Dataset("compustat_short_interest", "raw", "Compustat short interest", "_data/Compustat_short_interest.parquet",
            "pull_anomaly_inputs:short_interest", "src/pull_short_interest.py", "Compustat", "Subscription",
            "Short interest from the legacy and current Compustat tables, linked to CRSP.",
            wrds_tables="comp.sec_shortint_legacy, comp.sec_shortint, crsp.ccmxpf_lnkhist"),
    Dataset("wfr", "raw", "WRDS Financial Ratios by year", "_data/WFR",
            "pull_wfr_inputs", "src/pull_wfr.py", "WRDS Financial Ratios", "Subscription",
            "Monthly financial ratios by permno, 1970 to 2025 (not the full set of 80: some ratios are absent from the current table).",
            wrds_tables="wrdsapps_finratio_ccm.firm_ratio_ccm", date_col="public_date", is_dir=True),
    # ---- raw, public -------------------------------------------------------
    Dataset("kozak_anomalies_daily", "raw", "Authors' 50 anomaly portfolios, daily", "_data/kozak/managed_portfolios_anom_d_50.csv",
            "pull:kozak", "src/pull_kozak_data.py", "Authors' posted portfolios", "Public",
            "The authors' daily returns of the 50 long-short anomaly portfolios, to 2017 (the reference data).",
            date_col="date"),
    Dataset("kozak_ff25_daily", "raw", "Fama-French 25 portfolios, daily", "_data/kozak/25_Portfolios_5x5_Daily_average_value_weighted_returns_daily.csv",
            "pull:kozak", "src/pull_kozak_data.py", "Authors' posted portfolios", "Public",
            "Daily value-weighted returns of the 25 size and book-to-market portfolios (the warm-up in the paper's Figure 2).",
            date_col="date"),
    Dataset("kozak_ff_factors_daily", "raw", "Fama-French three factors, daily", "_data/kozak/F-F_Research_Data_Factors_daily.csv",
            "pull:kozak", "src/pull_kozak_data.py", "Authors' posted portfolios", "Public",
            "Daily Fama-French three factors, as posted with the authors' data.", date_col="date"),
    Dataset("siccodes49", "raw", "Fama-French 49 industry definitions", "_data/Siccodes49.zip",
            "pull_industry_mapping", "src/build_anomaly_caches.py (pull_industry_mapping)", "Fama-French factors", "Public",
            "SIC-code ranges of the 49 industries from Ken French's data library (a zip file, so not a registrable table).",
            registered=False),
    # ---- clean -------------------------------------------------------------
    Dataset("daily_anomaly_characteristics", "clean", "Daily-return anomaly characteristics", "_data/daily_anomaly_characteristics.parquet",
            "anomaly_caches:daily", "src/build_anomaly_caches.py (build_daily_cache)", "CRSP", "Subscription",
            "Monthly characteristics computed from daily returns (betas, volatility, liquidity).",
            upstream=("raw_crsp_daily", "raw_crsp_dsi", "raw_ff_factors_daily"), date_col="date"),
    Dataset("share_anomaly_characteristics", "clean", "Share-based anomaly characteristics", "_data/share_anomaly_characteristics.parquet",
            "anomaly_caches:shares", "src/build_anomaly_caches.py (build_share_cache)", "CRSP", "Subscription",
            "Monthly characteristics from shares outstanding and listing dates.",
            upstream=("raw_crsp_listing_dates", "raw_crsp_monthly_shares")),
    Dataset("industry_anomaly_characteristics", "clean", "Industry anomaly characteristics", "_data/industry_anomaly_characteristics.parquet",
            "anomaly_caches:industry", "src/build_anomaly_caches.py (build_industry_cache)", "CRSP", "Subscription",
            "Monthly industry-based characteristics (industry momentum, industry reversals).",
            upstream=("raw_crsp_daily", "raw_siccodes49", "clean_daily_anomaly_characteristics")),
    Dataset("short_interest_characteristic", "clean", "Short-interest characteristic", "_data/short_interest_characteristic.parquet",
            "anomaly_caches:short_interest", "src/build_anomaly_caches.py (build_short_interest)", "Compustat", "Subscription",
            "Monthly short interest scaled by shares outstanding, lagged one month.",
            upstream=("raw_crsp_monthly_shares", "raw_compustat_short_interest")),
    Dataset("anomaly50_characteristics", "clean", "Characteristics of the 50 anomalies", "_data/anomaly50_characteristics.parquet",
            "anomaly50_characteristics", "src/build_anomaly_caches.py (build_full_cache)", "CRSP", "Subscription",
            "One row per stock and date with the 50 anomaly characteristics.",
            upstream=("raw_crsp_comp_link", "raw_crsp_daily", "raw_compustat_annual_anomalies",
                      "raw_compustat_quarterly_anomalies", "clean_daily_anomaly_characteristics",
                      "clean_industry_anomaly_characteristics", "clean_share_anomaly_characteristics",
                      "clean_short_interest_characteristic")),
    Dataset("anomaly50_market_cap", "clean", "Market capitalization for portfolio weights", "_data/anomaly50_market_cap.parquet",
            "anomaly50_characteristics", "src/build_anomaly_caches.py (build_full_cache)", "CRSP", "Subscription",
            "Prior-day market capitalization of each stock, used for the value weights.",
            upstream=("raw_crsp_comp_link", "raw_crsp_daily", "raw_compustat_annual_anomalies",
                      "raw_compustat_quarterly_anomalies", "clean_daily_anomaly_characteristics",
                      "clean_industry_anomaly_characteristics", "clean_share_anomaly_characteristics",
                      "clean_short_interest_characteristic")),
    # ---- own-build portfolios ------------------------------------------------
    Dataset("anom50inter", "portfolio", "Own build: 1,375 anomaly and interaction portfolios, daily", "_data/returns_anom50inter_own_daily.parquet",
            "table3_portfolios:a", "src/build_table3_inputs.py, src/build_portfolios.py", "CRSP", "Subscription",
            "Daily returns of the 50 anomalies plus squares and interactions (Table 3a, row 3 of Table 4).",
            upstream=("raw_crsp_daily", "raw_ff_factors_daily", "clean_anomaly50_characteristics", "clean_anomaly50_market_cap"),
            date_col="date"),
    Dataset("wfr80inter", "portfolio", "Own build: financial-ratio interaction portfolios, daily", "_data/returns_wfr80inter_own_daily.parquet",
            "table3_portfolios:b", "src/build_table3_inputs.py, src/build_portfolios.py", "WRDS Financial Ratios", "Subscription",
            "Daily returns of the financial-ratio portfolios with interactions (Table 3b).",
            upstream=("raw_crsp_daily", "raw_ff_factors_daily", "raw_wfr"), date_col="date"),
    Dataset("anom50", "portfolio", "Own build: 50 anomaly portfolios, daily", "_data/returns_anom50_own_daily.parquet",
            "extract_base_portfolios:anom50", "src/extract_base_portfolios.py", "CRSP", "Subscription",
            "The base 50 anomaly portfolios, extracted from the 1,375; used by the update, the extension and the validation.",
            upstream=("portfolio_anom50inter",), date_col="date"),
    Dataset("wfr80", "portfolio", "Own build: financial-ratio portfolios, daily", "_data/returns_wfr80_own_daily.parquet",
            "extract_base_portfolios:wfr80", "src/extract_base_portfolios.py", "WRDS Financial Ratios", "Subscription",
            "The base financial-ratio portfolios, extracted from the interaction set (row 2 of Table 4).",
            upstream=("portfolio_wfr80inter",), date_col="date"),
)

BY_KEY = {d.key: d for d in DATASETS}

# Exhibits registered in chartbook.toml: ChartBook key -> registered upstream datasets.
EXHIBIT_UPSTREAM: dict[str, tuple[str, ...]] = {
    "s1_validation_anomaly50": ("portfolio_anom50", "raw_kozak_anomalies_daily"),
    "s2_replication_fig2a_data": ("raw_kozak_ff25_daily", "raw_kozak_ff_factors_daily"),
    "s2_replication_fig2b_data": ("raw_kozak_ff25_daily", "raw_kozak_ff_factors_daily"),
    "s2_replication_table_1a": ("raw_kozak_anomalies_daily",),
    "s2_replication_table_3a": ("portfolio_anom50inter",),
    "s2_replication_table_3b": ("portfolio_wfr80inter",),
    "s2_replication_table_4_row2_wfr": ("portfolio_wfr80",),
    "s2_replication_table_4_row3_interactions": ("portfolio_anom50inter",),
    "s3_update_table_3a": ("portfolio_anom50inter",),
    "s3_update_table_3b": ("portfolio_wfr80inter",),
    "s3_update_shrinkage_path": ("portfolio_anom50",),
    "s4_extension_metrics": ("portfolio_anom50",),
    "s4_extension_kappa_path": ("portfolio_anom50",),
    "s5_robustness_portfolio_set": ("portfolio_anom50",),
    "s5_robustness_variants": ("portfolio_anom50",),
}


def upstream_ids(d: Dataset) -> tuple[str, ...]:
    """Upstream dataset keys, as ChartBook keys (`s0_<role>_<id>`)."""
    return tuple(f"s0_{u}" for u in d.upstream)


def _by_short() -> dict[str, Dataset]:
    return {f"{d.role}_{d.id}": d for d in DATASETS}


def resolve(short: str) -> Dataset:
    return _by_short()[short]


# Exhibits registered in chartbook.toml: ChartBook key -> (doit task, output table).
EXHIBIT_TASK: dict[str, tuple[str, str]] = {
    "s1_validation_anomaly50": ("validate_anomaly50", "_output/anomaly50_validation.parquet"),
    "s2_replication_fig2a_data": ("ff25_warmup", "_output/fig2a_l2_model_selection.parquet"),
    "s2_replication_fig2b_data": ("ff25_warmup", "_output/fig2b_sparsity.parquet"),
    "s2_replication_table_1a": ("replication_table_1a", "_output/table_1a_replication.parquet"),
    "s2_replication_table_3a": ("replication_table_3:a", "_output/table_3a_comparison.parquet"),
    "s2_replication_table_3b": ("replication_table_3:b", "_output/table_3b_comparison.parquet"),
    "s2_replication_table_4_row2_wfr": ("replication_table_4_own:wfr80", "_output/table_4_wfr80.parquet"),
    "s2_replication_table_4_row3_interactions": ("replication_table_4_own:anom50inter", "_output/table_4_anom50inter.parquet"),
    "s3_update_table_3a": ("update_table_3_and_path:table3a", "_output/update_table_3a.parquet"),
    "s3_update_table_3b": ("update_table_3_and_path:table3b", "_output/update_table_3b.parquet"),
    "s3_update_shrinkage_path": ("update_table_3_and_path:path", "_output/update_shrinkage_path.parquet"),
    "s4_extension_metrics": ("extension_outputs", "_output/extension_metrics.parquet"),
    "s4_extension_kappa_path": ("extension_outputs", "_output/extension_kappa_path.parquet"),
    "s5_robustness_portfolio_set": ("extension_outputs", "_output/extension_metrics_35.parquet"),
    "s5_robustness_variants": ("extension_robustness", "_output/extension_robustness.parquet"),
}
