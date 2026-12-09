"""Integration test of the own-build pipeline on a tiny synthetic CRSP/Compustat world."""

import numpy as np
import pandas as pd
import pytest

import own_build


def write_world(tmp_path, n_stocks=12, years=(2000, 2001, 2002, 2003)):
    """Daily CRSP parquet files, a Compustat annual file and a link table for fake stocks."""
    rng = np.random.default_rng(0)
    (tmp_path / "CRSP_daily").mkdir()
    for year in years:
        days = pd.bdate_range(f"{year}-01-01", f"{year}-12-31")
        rows = []
        for permno in range(1, n_stocks + 1):
            level = 20.0 * (1 + 0.1 * permno)
            for d in days:
                ret = rng.normal(0.0004, 0.015)
                level *= 1 + ret
                rows.append(dict(permno=permno, date=d, ret=ret, prc=level, vol=1e5, market_cap=level * 1e7,
                                 shrout=1e7, primaryexch="N", siccd=3571))
        pd.DataFrame(rows).to_parquet(tmp_path / "CRSP_daily" / f"CRSP_daily_{year}.parquet")
    comp = []
    for permno in range(1, n_stocks + 1):
        for fy in range(1998, 2004):
            comp.append(dict(
                gvkey=f"{permno:03d}", datadate=pd.Timestamp(f"{fy}-12-31"), fyear=fy,
                at=100.0 + 10 * permno + 5 * (fy - 1998), act=40.0, che=10.0, lct=20.0, dlc=5.0, dltt=20.0,
                txp=1.0, mib=0.0, pstk=0.0, ceq=50.0, seq=50.0, txditc=0.0, pstkrv=np.nan, pstkl=np.nan,
                ppegt=80.0, ppent=60.0, invt=10.0, rect=15.0, aco=3.0, intan=5.0, ao=4.0, ap=8.0, lco=6.0,
                lo=4.0, sale=120.0 + permno, revt=120.0 + permno, cogs=70.0, gp=50.0 + permno, ib=10.0 + permno,
                ni=10.0, dp=5.0, capx=9.0, dltis=2.0, prstkc=1.0, sstk=0.5, dvt=2.0, oancf=12.0, xsga=20.0,
                xint=1.0, ebit=15.0, sich=3571.0,
            ))
    pd.DataFrame(comp).to_parquet(tmp_path / own_build.COMPUSTAT_ANNUAL)
    link = pd.DataFrame(dict(
        gvkey=[f"{p:03d}" for p in range(1, n_stocks + 1)], permno=list(range(1, n_stocks + 1)),
        linktype="LC", linkprim="P", linkdt=pd.Timestamp("1990-01-01"), linkenddt=pd.NaT,
    ))
    link.to_parquet(tmp_path / own_build.LINK_TABLE)


def test_pipeline_produces_all_implemented_characteristics_and_portfolio_returns(tmp_path):
    write_world(tmp_path)
    chars, cap = own_build.build_characteristics(tmp_path, [2000, 2001, 2002, 2003], first_formation="2001-12-31")
    assert chars.index.names == ["date", "permno"] and chars.index.equals(cap.index)
    for column in ["mom12", "size", "value", "prof", "growth", "valprof", "valmom"]:
        assert column in chars.columns
    # value = BE / December ME in millions: a sane positive number for the synthetic world
    assert (chars["value"].dropna() > 0).all() and chars["value"].notna().mean() > 0.5

    import build_portfolios as bp
    from compare_with_posted import parquet_window_provider

    window = parquet_window_provider({2000, 2001, 2002, 2003}, own_build.daily_loader(tmp_path))
    ours = bp.build_portfolio_returns(chars, cap, window)
    assert set(chars.columns) <= {c[2:] for c in ours.columns}
    assert ours.index.name == "date" and ours.notna().any().all()


def test_compustat_free_run_uses_only_price_characteristics(tmp_path):
    write_world(tmp_path)
    chars, _ = own_build.build_characteristics(tmp_path, [2000, 2001, 2002, 2003], "2001-12-31", compustat=False)
    assert "value" not in chars.columns and "mom12" in chars.columns


def test_chunked_compustat_characteristics_equal_the_unchunked_result(tmp_path):
    write_world(tmp_path)
    years = [2000, 2001, 2002, 2003]
    panel = own_build.cmp_.build_monthly_panel(years, own_build.daily_loader(tmp_path))
    price_chars, _ = own_build.pcc.price_characteristics(panel)
    price_chars = price_chars[price_chars.index.get_level_values("date") >= pd.Timestamp("2001-12-31")]
    whole = own_build.compustat_characteristics(tmp_path, panel, price_chars, chunk_months=10_000)
    chunked = own_build.compustat_characteristics(tmp_path, panel, price_chars, chunk_months=5)
    pd.testing.assert_frame_equal(whole, chunked)


def test_chunked_build_equals_the_unchunked_build_wherever_history_is_sufficient(tmp_path):
    """The chunk size must not change the result (warm-up years supply the history)."""
    write_world(tmp_path, years=(1998, 1999, 2000, 2001, 2002, 2003))
    years = [1998, 1999, 2000, 2001, 2002, 2003]
    whole, whole_cap = own_build.build_characteristics(tmp_path, years, "2000-12-31", chunk_years=100, warmup_years=6)
    small, small_cap = own_build.build_characteristics(tmp_path, years, "2000-12-31", chunk_years=1, warmup_years=6)
    assert whole.index.equals(small.index) and whole_cap.index.equals(small_cap.index)
    pd.testing.assert_frame_equal(whole, small)
    pd.testing.assert_series_equal(whole_cap, small_cap)


def test_chunking_does_not_drop_or_duplicate_months(tmp_path):
    write_world(tmp_path, years=(1999, 2000, 2001, 2002))
    chars, _ = own_build.build_characteristics(tmp_path, [1999, 2000, 2001, 2002], "2000-12-31", chunk_years=1, warmup_years=2)
    months = chars.index.get_level_values("date").unique()
    assert not months.duplicated().any()
    assert months.min() == pd.Timestamp("2000-12-31") and months.max() < pd.Timestamp("2002-12-31")


def test_returns_table_is_built_validated_and_saved(tmp_path):
    write_world(tmp_path)
    years = [2000, 2001, 2002, 2003]
    days = pd.bdate_range("2000-01-01", "2003-12-31")
    rng = np.random.default_rng(3)
    pd.DataFrame(
        {"date": days, "mktrf": rng.normal(0.0003, 0.01, len(days)), "smb": 0.0, "hml": 0.0, "rf": 0.0001, "umd": 0.0}
    ).to_parquet(tmp_path / "FF_factors_daily.parquet")
    with pytest.warns(UserWarning, match="no variation"):  # 60-month characteristics need more history
        table = own_build.build_returns_table(
            tmp_path, years, first_formation="2001-12-31", window=("2002-01-01", "2002-12-31")
        )
    from returns_table import load_returns_table, returns_table_path

    path = returns_table_path("anom50", "own", "daily", data_dir=tmp_path)
    assert path.is_file()
    loaded = load_returns_table(path)  # validates on read
    pd.testing.assert_frame_equal(loaded, table, check_freq=False)
    assert {"rme", "rf", "mkt", "r_mom12", "r_size"} <= set(table.columns)
