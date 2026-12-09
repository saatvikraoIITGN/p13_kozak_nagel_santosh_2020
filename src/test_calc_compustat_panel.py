"""Tests for the Compustat cleaning, linking, lagging and alignment."""

import numpy as np
import pandas as pd
import pytest

import calc_compustat_panel as cp


def comp_rows():
    return pd.DataFrame(
        {
            "gvkey": ["001", "001", "001", "001"],
            "datadate": pd.to_datetime(["1999-12-31", "2000-06-30", "2000-12-31", "2001-12-31"]),
            "at": [100.0, 110.0, 120.0, 150.0],
            "seq": [40.0, 41.0, 42.0, np.nan],
            "ceq": [38.0, 39.0, 40.0, 50.0],
            "pstk": [2.0, 2.0, 2.0, 5.0],
            "pstkrv": [3.0, np.nan, np.nan, np.nan],
            "pstkl": [2.5, np.nan, np.nan, np.nan],
            "txditc": [1.0, np.nan, 2.0, np.nan],
        }
    )


def test_book_equity_uses_preferred_priority_and_requires_a_positive_value():
    be = cp.book_equity(comp_rows())
    assert be.iloc[0] == pytest.approx(40 + 1 - 3)  # preferred = redemption value 3
    assert be.iloc[1] == pytest.approx(41 + 0 - 2)  # falls back to par value; missing txditc -> 0
    assert be.iloc[3] == pytest.approx(50 + 5 + 0 - 5)  # seq missing -> ceq + pstk, less preferred
    negative = comp_rows().assign(seq=[-1.0] * 4)
    assert cp.book_equity(negative).isna().all()


def test_annual_panel_keeps_the_latest_fiscal_year_end_in_a_calendar_year():
    panel = cp.annual_panel(comp_rows())
    assert panel["cal_year"].tolist() == [1999, 2000, 2001]
    assert panel.loc[panel["cal_year"] == 2000, "datadate"].iloc[0] == pd.Timestamp("2000-12-31")


def ccm_rows():
    return pd.DataFrame(
        {
            "gvkey": ["001", "001", "001", "002"],
            "permno": [10, 11, 12, 20],
            "linktype": ["LC", "LU", "LS", "LC"],
            "linkprim": ["C", "P", "P", "P"],
            "linkdt": pd.to_datetime(["1990-01-01"] * 4),
            "linkenddt": [pd.NaT, pd.NaT, pd.NaT, pd.Timestamp("1995-12-31")],
        }
    )


def test_link_prefers_primary_links_ignores_other_link_types_and_respects_dates():
    annual = cp.annual_panel(comp_rows())
    annual2 = pd.concat([annual, annual.assign(gvkey="002")], ignore_index=True)
    out = cp.link_to_permno(annual2, ccm_rows())
    # gvkey 001: LC/C (10) vs LU/P (11): primary beats C, so 11; LS (12) is not an allowed type
    assert set(out.loc[out["gvkey"] == "001", "permno"]) == {11}
    assert out[out["gvkey"] == "002"].empty  # its link ended in 1995, before these fiscal years


def test_lags_come_from_consecutive_fiscal_years_and_stay_missing_across_gaps():
    annual = cp.annual_panel(comp_rows())
    out = cp.add_lags(annual).set_index("cal_year")
    assert out.loc[2000, "at_l1"] == 100.0 and out.loc[2001, "at_l1"] == 120.0
    assert np.isnan(out.loc[1999, "at_l1"])
    assert out.loc[2001, "at_l2"] == 100.0
    gap = annual[annual["cal_year"] != 2000]
    assert np.isnan(cp.add_lags(gap).set_index("cal_year").loc[2001, "at_l1"])


def test_formation_months_use_the_authors_timing_rule():
    # formation month m applies to returns of m+1: July-Dec return months use Y-1, Jan-Jun use Y-2
    dates = pd.to_datetime(["2001-05-31", "2001-06-30", "2001-12-31", "2002-05-31", "2002-06-30"])
    assert cp.fiscal_year_for_formation(dates).tolist() == [1999, 2000, 2000, 2000, 2001]


def test_december_market_equity_is_in_millions_to_match_compustat():
    months = pd.to_datetime(["2000-11-30", "2000-12-31", "2001-12-31"])
    me = pd.DataFrame({10: [5e9, 6e9, np.nan]}, index=months)
    out = cp.december_market_equity(me)
    assert out.loc[(10, 2000)] == pytest.approx(6000.0)  # $6 billion = 6,000 $ millions
    assert (10, 2001) not in out.index  # missing December is dropped


def test_align_attaches_the_right_fiscal_year_and_december_market_equity():
    annual = cp.add_lags(cp.link_to_permno(cp.annual_panel(comp_rows()), ccm_rows()))
    months = pd.date_range("1999-12-31", "2000-12-31", freq="ME")
    me_wide = pd.DataFrame({11: np.arange(1.0, 14.0) * 1e9}, index=months)
    me_dec = cp.december_market_equity(me_wide)
    index = pd.MultiIndex.from_tuples(
        [(pd.Timestamp("2001-06-30"), 11), (pd.Timestamp("2001-05-31"), 11)], names=["date", "permno"]
    )
    out = cp.align_to_formation(index, annual, me_dec)
    # June 2001 formation -> July 2001 returns -> fiscal year 2000 (at = 120)
    assert out.loc[(pd.Timestamp("2001-06-30"), 11), "at"] == 120.0
    # May 2001 formation -> June 2001 returns -> fiscal year 1999 (at = 100)
    assert out.loc[(pd.Timestamp("2001-05-31"), 11), "at"] == 100.0
    assert out.loc[(pd.Timestamp("2001-06-30"), 11), "me_dec"] == pytest.approx(13000.0)  # Dec 2000


def test_two_firms_linked_to_one_stock_in_a_year_leave_a_single_row():
    annual = cp.annual_panel(comp_rows())
    other = annual.assign(gvkey="003", at=999.0)
    ccm = pd.DataFrame(
        {
            "gvkey": ["001", "003"],
            "permno": [11, 11],  # both firms link to the same stock over the same years
            "linktype": ["LC", "LU"],
            "linkprim": ["P", "C"],
            "linkdt": pd.to_datetime(["1990-01-01", "1990-01-01"]),
            "linkenddt": [pd.NaT, pd.NaT],
        }
    )
    out = cp.link_to_permno(pd.concat([annual, other], ignore_index=True), ccm)
    assert not out.duplicated(["permno", "cal_year"]).any()
    assert set(out["gvkey"]) == {"001"}  # the primary, LC link wins


def test_alignment_fails_loudly_on_duplicate_stock_years():
    annual = cp.add_lags(cp.link_to_permno(cp.annual_panel(comp_rows()), ccm_rows()))
    duplicated = pd.concat([annual, annual.iloc[[0]]], ignore_index=True)
    index = pd.MultiIndex.from_tuples([(pd.Timestamp("2001-05-31"), 11)], names=["date", "permno"])
    me_dec = pd.Series([1.0], index=pd.MultiIndex.from_tuples([(11, 1999)], names=["permno", "cal_year"]))
    with pytest.raises(ValueError, match="number of rows"):
        cp.align_to_formation(index, duplicated, me_dec)


def test_nullable_pandas_dtypes_are_normalized_so_missing_comparisons_are_false_not_missing():
    comp = comp_rows()
    nullable = comp.copy()
    for column in ["at", "seq", "ceq", "pstk", "pstkrv", "pstkl", "txditc"]:
        nullable[column] = nullable[column].astype("Float64")
    nullable.loc[0, "at"] = pd.NA
    out = cp.annual_panel(nullable)
    assert all(str(out[c].dtype) == "float64" for c in ["at", "seq", "ceq", "pstk", "pstkrv", "pstkl", "txditc"])
    # the property the characteristic code relies on: a comparison with a missing value is False
    assert not bool((out["at"] > 0).isna().any())
    assert (out["at"] > 0).tolist() == [False, True, True]  # 1999 assets are missing
    # and the result equals the one from plain floats wherever data is present
    plain = cp.annual_panel(comp)
    pd.testing.assert_series_equal(out["be"].iloc[1:].reset_index(drop=True), plain["be"].iloc[1:].reset_index(drop=True))


def test_to_float64_leaves_keys_and_dates_alone():
    frame = pd.DataFrame({"gvkey": pd.array(["001"], dtype="string"), "x": pd.array([1], dtype="Int64"),
                          "datadate": pd.to_datetime(["2000-12-31"])})
    out = cp.to_float64(frame)
    assert str(out["x"].dtype) == "float64" and str(out["gvkey"].dtype) == "string"
    assert str(out["datadate"].dtype).startswith("datetime64")
