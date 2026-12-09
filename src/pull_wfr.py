"""Download WRDS Financial Ratios data for Table 3, Panel B.

Retrieve firm-level financial ratios linked to CRSP PERMNO
from wrdsapps_finratio_ccm.firm_ratio_ccm.

Preserve public availability dates for point-in-time portfolio
formation. Cache raw observations in yearly parquet files
under DATA_DIR/WFR.

Download all 70 available ratios before applying research
filters in the portfolio construction stage.
"""
from pathlib import Path
import pandas as pd
from settings import config

# Authors' map contains 72 names, of which the two forward PEG ratios are
# absent from the user's current WRDS table. This is not the full 80-characteristic set.
RATIOS = '''capital_ratio equity_invcap debt_invcap totdebt_invcap at_turn inv_turn pay_turn rect_turn sale_equity sale_invcap sale_nwc invt_act rect_act fcf_ocf ocf_lct cash_debt cash_lt cfm short_debt profit_lct curr_debt debt_ebitda dltt_be int_debt int_totdebt lt_debt lt_ppent cash_conversion cash_ratio curr_ratio quick_ratio accrual rd_sale adv_sale staff_sale efftax gprof aftret_eq aftret_equity aftret_invcapx gpm npm opmad opmbd pretret_earnat pretret_noa ptpm roa roce roe de_ratio debt_assets debt_at debt_capital intcov intcov_ratio dpr peg_trailing bm capei divyield evm pcf pe_exi pe_inc pe_op_basic pe_op_dil ps ptb be'''.split()


def pull_wfr(db, data_dir, first_year=1970, last_year=2025):
    """Download and cache annual WRDS financial ratio observations.

    Parameters
    ----------
    db : wrds.Connection
        Active WRDS database connection.
    data_dir : str or Path
        Directory for cached data.
    first_year : int
        First calendar year to download, inclusive.
    last_year : int
        Final calendar year to download, inclusive.

    Existing yearly parquet files are skipped.
    """
    folder = Path(data_dir) / 'WFR'; folder.mkdir(parents=True, exist_ok=True)
    columns = ['permno','public_date','adate','qdate', *RATIOS]
    for year in range(first_year, last_year+1):
        path = folder / f'wfr_{year}.parquet'
        if path.exists():
            continue
        query = f"SELECT {', '.join(columns)} FROM wrdsapps_finratio_ccm.firm_ratio_ccm WHERE public_date >= '{year}-01-01' AND public_date < '{year+1}-01-01' AND permno IS NOT NULL"
        result = db.connection.exec_driver_sql(query)
        frame = pd.DataFrame(result.fetchall(), columns=columns)
        frame.to_parquet(path, index=False)
        print(year, len(frame), flush=True)


if __name__ == '__main__':
    import argparse
    import wrds

    parser = argparse.ArgumentParser()
    parser.add_argument('--first-year', type=int, default=1970)
    parser.add_argument('--last-year', type=int, default=config("END_DATE").year)
    args = parser.parse_args()

    db = wrds.Connection(
        wrds_username=config('WRDS_USERNAME', default='', cast=str)
    )

    try:
        pull_wfr(
            db,
            config('DATA_DIR'),
            first_year=args.first_year,
            last_year=args.last_year
        )
    finally:
        db.close()