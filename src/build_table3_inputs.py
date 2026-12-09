"""Construct characteristic-managed portfolios for Table 3.

Panel A uses independently constructed anomaly characteristics.
Panel B uses WRDS financial ratios and lagged monthly stock returns.

Constructs daily returns for individual characteristics, pairwise
interactions, squares, and cubes using the shared portfolio engine.
Saves the resulting returns tables as parquet files for SDF estimation.
"""
import argparse
from pathlib import Path
import pandas as pd
import build_portfolios as bp
from own_build import build_characteristics, daily_loader
from calc_monthly_panel import build_monthly_panel
from compare_with_posted import parquet_window_provider
from assemble_own_returns_table import assemble_returns_table
from pull_ff_daily import load_ff_daily
from pull_wfr import RATIOS
from returns_table import save_returns_table, returns_table_path
from settings import config

# Exclude two ratios because of their short history, not because they are
# absent from the authors' list: pe_op_basic begins in August 1986 and
# pe_op_dil in February 1988, which would remove most of the 1970-2017 sample
# from the complete-case estimation. The remaining 68 ratios plus 12 lagged
# returns give the 80 characteristics; this count is a consequence of the
# coverage rule, and the authors' exact list could not be confirmed.
WFR_RATIOS = [
    ratio for ratio in RATIOS
    if ratio not in ["pe_op_basic", "pe_op_dil"]
]

def lagged_monthly_returns(panel, index):
    """Construct 12 individual monthly return characteristics.

    Lag 1 is the return in the formation month, which is
    the month immediately preceding portfolio holding.

    Match by calendar month and PERMNO so missing months
    are not incorrectly treated as consecutive observations.
    """
    returns = panel.set_index(["month", "permno"])["ret"]

    lags = pd.DataFrame(index=index)

    dates = index.get_level_values("date")
    permnos = index.get_level_values("permno")

    for lag in range(1, 13):
        lookup = pd.MultiIndex.from_arrays([
            dates - pd.offsets.MonthEnd(lag - 1),
            permnos
        ])

        lags[f"retlag{lag}"] = returns.reindex(lookup).to_numpy()

    return lags


def align_wfr(raw, index, label=''):
    """Align raw WFR records to (month-end, permno) using public availability dates.

    A record is usable from the month-end of its ``public_date``; the latest
    record within a month wins and conflicting rows raise. Ratios are numeric
    with infinities set to missing, and underscores are removed from names.
    """
    raw = raw.copy()
    raw['public_date'] = pd.to_datetime(raw.public_date)
    raw['date'] = raw.public_date + pd.offsets.MonthEnd(0)
    raw['permno'] = raw.permno.astype(int)
    raw = raw.sort_values(['public_date', 'qdate', 'adate'])

    # Do not silently choose between conflicting same-date observations.
    latest = raw.groupby(['date', 'permno']).public_date.transform('max')
    raw = raw.loc[raw.public_date == latest].drop_duplicates(
        ['date', 'permno', *RATIOS]
    )

    if raw.duplicated(['date', 'permno']).any():
        raise ValueError(f'Conflicting WFR records in {label}; inspect before proceeding')

    chars = raw.set_index(['date', 'permno'])[WFR_RATIOS].reindex(index)
    chars = chars.apply(pd.to_numeric, errors='raise').replace(
        [float('inf'), float('-inf')], float('nan')
    )
    chars.columns = [c.replace('_', '') for c in chars.columns]
    return chars


def wfr_characteristics(data_dir, years):
    """Construct monthly WFR characteristics and market capitalizations.

    Align financial ratios to their public availability dates to avoid
    look-ahead bias. Retain the full CRSP market capitalization universe
    for subsequent portfolio construction.

    Returns
    -------
    chars : pd.DataFrame
        Monthly stock characteristics indexed by date and PERMNO.
    cap : pd.Series
        Month-end market capitalizations with the same index.
    """
    pieces, caps = [], []
    loader = daily_loader(data_dir)
    previous_panel = build_monthly_panel([min(years) - 1], loader)

    for year in years:
        panel = build_monthly_panel([year], loader)
        cap = panel.set_index(['month', 'permno']).me.sort_index()
        cap.index = cap.index.set_names(['date', 'permno'])

        raw = pd.read_parquet(Path(data_dir) / 'WFR' / f'wfr_{year}.parquet')
        chars = align_wfr(raw, cap.index, year)

        # Add 12 lagged monthly return characteristics.
        history = pd.concat([previous_panel, panel], ignore_index=True)
        lags = lagged_monthly_returns(history, cap.index)
        chars = pd.concat([chars, lags], axis=1)

        previous_panel = panel

        pieces.append(chars)
        caps.append(cap)

    return pd.concat(pieces), pd.concat(caps)


def build(panel, data_dir, end_year):
    """Construct and save daily interaction portfolios for Table 3.

    Parameters
    ----------
    panel : str
        'a' for anomaly characteristics or 'b' for WFR characteristics.
    data_dir : Path
        Directory containing cached CRSP, WFR, and factor data.
    end_year : int
        Final year of portfolio construction.

    Saves a daily returns table with portfolios scaled to market
    volatility over the paper's sample period.
    """
    if panel == 'a':
        years = list(range(1960,end_year+1))
        chars = pd.read_parquet(data_dir / "anomaly50_characteristics.parquet")
        cap = pd.read_parquet(data_dir / "anomaly50_market_cap.parquet")["market_cap"]

        assert chars.shape[1] == 50
        assert chars.index.is_unique
        assert chars.index.equals(cap.index)
        start, name = '1974-02-01','anom50inter'
    else:
        years = list(range(1970,end_year+1))
        chars, cap = wfr_characteristics(data_dir, years)
        start, name = '1970-02-01','wfr80inter'
    keep = chars.index.get_level_values(0) < pd.Timestamp(f'{end_year}-12-31')
    chars, cap = chars.loc[keep], cap.loc[keep]
    print(f'{panel}: {chars.shape[1]} characteristics; building interactions', flush=True)
    window = parquet_window_provider(set(years), daily_loader(data_dir))
    raw = bp.build_portfolio_returns(chars, cap, window, interactions=True)
    table = assemble_returns_table(raw, load_ff_daily(data_dir), (start,'2017-12-31'), drop_constant=True)
    path = returns_table_path(name,'own','daily',data_dir=data_dir)
    save_returns_table(table,path)
    print(path, table.shape, flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('panel',choices=['a','b'])
    p.add_argument('--end-year',type=int,default=2017)
    args = p.parse_args()
    build(args.panel, Path(config('DATA_DIR')), args.end_year)
