"""Output filenames produced by the WRDS pull scripts."""

COMPUSTAT_FILE = "Compustat.parquet"
CRSP_STOCK_CIZ_FILE = "CRSP_stock_ciz.parquet"
CRSP_COMP_LINK_TABLE_FILE = "CRSP_Comp_Link_Table.parquet"
FF_FACTORS_FILE = "FF_FACTORS.parquet"

CRSP_COMPUSTAT_OUTPUT_FILES = (
    COMPUSTAT_FILE,
    CRSP_STOCK_CIZ_FILE,
    CRSP_COMP_LINK_TABLE_FILE,
    FF_FACTORS_FILE,
)

# Daily CRSP pulls (issue #7). The daily stock file is stored one parquet file
# per calendar year inside CRSP_DAILY_DIR_NAME; the manifest lists the years
# present and is the single doit target for the whole pull.
CRSP_DAILY_DIR_NAME = "CRSP_daily"
CRSP_DAILY_MANIFEST_FILE = "CRSP_daily_manifest.json"
CRSP_DSI_FILE = "CRSP_dsi.parquet"

# Authors' posted data (github.com/serhiykozak/SCS), stored in KOZAK_DIR_NAME.
KOZAK_DIR_NAME = "kozak"

# Daily Fama-French factors from WRDS (ff.factors_daily): market excess return, SMB, HML, RF, UMD.
FF_DAILY_FILE = "FF_factors_daily.parquet"

# Daily Fama-French five factors plus momentum from WRDS (ff.fivefactors_daily).
FF5_DAILY_FILE = "FF5_factors_daily.parquet"

# Pulls for the own-build anomaly characteristics (issues #17, #18, #47).
COMPUSTAT_ANNUAL_ANOMALY_FILE = "Compustat_annual_anomalies.parquet"
COMPUSTAT_QUARTERLY_ANOMALY_FILE = "Compustat_quarterly_anomalies.parquet"
CRSP_LISTING_FILE = "CRSP_listing_dates.parquet"
CRSP_MONTHLY_SHARES_FILE = "CRSP_monthly_shares.parquet"
FF49_SIC_FILE = "FF49_sic_ranges.parquet"

ANOMALY_PULL_OUTPUT_FILES = (
    COMPUSTAT_ANNUAL_ANOMALY_FILE,
    COMPUSTAT_QUARTERLY_ANOMALY_FILE,
    CRSP_LISTING_FILE,
    CRSP_MONTHLY_SHARES_FILE,
    FF49_SIC_FILE,
)
