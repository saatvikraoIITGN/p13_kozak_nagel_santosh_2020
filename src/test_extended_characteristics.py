"""Tests for supplemental anomaly characteristics."""

import numpy as np
import pandas as pd
import pytest

from calc_share_characteristics import (
    share_issuance,
    security_age,
)
from calc_quarterly_characteristics import (
    prepare_quarterly,
    align_quarterly,
    safe_ratio,
)
from calc_short_interest import short_interest_characteristic


def test_share_issuance():
    shares = pd.DataFrame({
        "permno": [1, 1, 1],
        "date": pd.to_datetime([
            "2020-06-30", "2021-06-30", "2021-07-31"
        ]),
        "shrout": [100, 120, 125],
        "mthcumfacshr": [1, 1, 1],
    })

    result = share_issuance(shares)

    june = (pd.Timestamp("2021-06-30"), 1)
    july = (pd.Timestamp("2021-07-31"), 1)

    assert result.loc[june, "nissa"] == pytest.approx(1.2)
    assert result.loc[june, "nissm"] == pytest.approx(100 / 120)
    assert result.loc[july, "nissa"] == pytest.approx(1.2)
    assert pd.isna(result.loc[july, "nissm"])


def test_stock_split_is_not_issuance():
    shares = pd.DataFrame({
        "permno": [1, 1],
        "date": pd.to_datetime([
            "2020-06-30", "2021-06-30"
        ]),
        "shrout": [100, 200],
        "mthcumfacshr": [1, 0.5],
    })

    result = share_issuance(shares)

    assert result.isna().all().all()


def test_security_age():
    index = pd.MultiIndex.from_tuples(
        [(pd.Timestamp("2021-06-30"), 1)],
        names=["date", "permno"],
    )

    listing = pd.DataFrame({
        "permno": [1],
        "listing_date": pd.to_datetime(["2020-06-30"]),
    })

    result = security_age(index, listing)

    assert result.iloc[0] == pytest.approx(np.log1p(12))


def test_short_interest_units_and_lag():
    short = pd.DataFrame({
        "permno": [1, 1],
        "datadate": pd.to_datetime([
            "2020-01-15", "2020-01-31"
        ]),
        "shortint": [5000, 10000],
    })

    shares = pd.DataFrame({
        "permno": [1],
        "date": pd.to_datetime(["2020-01-31"]),
        "shrout": [100],
    })

    result = short_interest_characteristic(short, shares)

    assert len(result) == 1
    assert result.index[0] == (pd.Timestamp("2020-02-29"), 1)
    assert result.iloc[0]["shortint"] == pytest.approx(0.1)


def quarterly_data():
    return pd.DataFrame({
        "gvkey": ["001", "001"],
        "datadate": pd.to_datetime([
            "2020-03-31", "2020-06-30"
        ]),
        "rdq": pd.to_datetime([
            "2020-05-15", "2020-08-15"
        ]),
        "fyearq": [2020, 2020],
        "fqtr": [1, 2],
        "ibq": [10, 20],
        "epspxq": [1, 2],
        "atq": [200, 220],
        "seqq": [100, 110],
        "ceqq": [100, 110],
        "pstkq": [0, 0],
        "txditcq": [0, 0],
    })


def test_quarterly_ratios():
    result = prepare_quarterly(quarterly_data())

    assert result.iloc[1]["roe"] == pytest.approx(0.2)
    assert result.iloc[1]["roa"] == pytest.approx(0.1)


def test_missing_quarter():
    data = quarterly_data()
    data.loc[1, "fqtr"] = 3

    result = prepare_quarterly(data)

    assert pd.isna(result.iloc[1]["roe"])
    assert pd.isna(result.iloc[1]["roa"])


def test_missing_reporting_date():
    data = quarterly_data()
    data.loc[1, "rdq"] = pd.NaT

    result = prepare_quarterly(data)

    assert result.iloc[1]["available_date"] == pd.Timestamp(
        "2020-12-30"
    )


def test_quarterly_no_lookahead():
    quarterly = prepare_quarterly(quarterly_data())

    links = pd.DataFrame({
        "gvkey": ["001"],
        "permno": [1],
        "linktype": ["LC"],
        "linkprim": ["P"],
        "linkdt": pd.to_datetime(["2010-01-01"]),
        "linkenddt": pd.to_datetime([None]),
    })

    dates = pd.date_range(
        "2020-01-31", "2020-08-31", freq="ME"
    )

    market_equity = pd.DataFrame(
        {1: 100_000_000.0}, index=dates
    )

    index = pd.MultiIndex.from_product(
        [dates, [1]], names=["date", "permno"]
    )

    result = align_quarterly(
        index, quarterly, links, market_equity
    )

    assert pd.isna(
        result.loc[(pd.Timestamp("2020-07-31"), 1), "roe"]
    )

    assert result.loc[
        (pd.Timestamp("2020-08-31"), 1), "roe"
    ] == pytest.approx(0.2)


def test_invalid_denominators():
    result = safe_ratio(
        pd.Series([1.0, 1.0, 1.0]),
        pd.Series([0.0, -1.0, 2.0]),
    )

    assert result.iloc[:2].isna().all()
    assert result.iloc[2] == pytest.approx(0.5)
