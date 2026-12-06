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

# Daily Fama-French factors from WRDS (ff.factors_daily): market excess return, SMB, HML, RF, UMD.
FF_DAILY_FILE = "FF_factors_daily.parquet"
