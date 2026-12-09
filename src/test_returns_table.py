"""Tests for the returns-table format, using a toy table."""

import numpy as np
import pandas as pd
import pytest

from returns_table import (
    complete_cases,
    cube_name,
    from_date_column,
    interaction_name,
    load_returns_table,
    parse_portfolio_name,
    portfolio_columns,
    portfolio_name,
    returns_table_path,
    save_returns_table,
    square_name,
    validate_returns_table,
)


def toy_table(n=30, with_mkt_rf=True, seed=0):
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2000-01-03", periods=n, name="date")
    table = pd.DataFrame(
        {
            "rme": rng.normal(0, 0.01, n),
            "r_value": rng.normal(0, 0.005, n),
            "r_mom12": rng.normal(0, 0.005, n),
            "r_value_sq": rng.normal(0, 0.005, n),
            "r_mom12_x_value": rng.normal(0, 0.005, n),
        },
        index=index,
    )
    if with_mkt_rf:
        table["rf"] = 0.0001
        table["mkt"] = table["rme"] + table["rf"]
    return table


def test_valid_toy_table_passes_and_returns_itself():
    table = toy_table()
    assert validate_returns_table(table) is table
    assert portfolio_columns(table) == ["r_value", "r_mom12", "r_value_sq", "r_mom12_x_value"]


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda t: t.reset_index(), "DatetimeIndex"),
        (lambda t: t.rename_axis("day"), "named 'date'"),
        (lambda t: t.iloc[::-1], "sorted"),
        (lambda t: pd.concat([t, t.iloc[[0]]]).sort_index(), "unique"),
        (lambda t: t.drop(columns="rme"), "market column"),
        (lambda t: t.assign(foo=0.0), "Unexpected columns"),
        (lambda t: t.drop(columns=[c for c in t.columns if c.startswith("r_")]), "No portfolio"),
        (lambda t: t.assign(r_value=t["r_value"].astype(str)), "float dtype"),
        (lambda t: t.assign(r_value=np.inf), "finite"),
        (lambda t: t.assign(r_value=np.nan), "no data"),
        (lambda t: t.assign(**{c: t[c] * 100 for c in t.columns if c.startswith("r_")}), "Portfolio returns look like"),
        (lambda t: t.assign(rme=t["rme"] * 100, mkt=np.nan, rf=np.nan).iloc[:, :5], "percent"),
        (lambda t: t.assign(rme=t["rme"] + 0.001), "rme must equal"),
        (lambda t: t.rename(columns={"r_value_sq": "r_value_squared_"}), "lower-case"),
    ],
)
def test_validator_rejects_malformed_tables(mutate, message):
    with pytest.raises(ValueError, match=message):
        validate_returns_table(mutate(toy_table()))


def test_market_only_table_is_allowed_without_mkt_and_rf():
    validate_returns_table(toy_table(with_mkt_rf=False))


def test_naming_conventions_roundtrip():
    assert portfolio_name("mom12") == "r_mom12"
    assert square_name("value") == "r_value_sq"
    assert interaction_name("value", "mom12") == interaction_name("mom12", "value") == "r_mom12_x_value"
    assert parse_portfolio_name("r_value") == ("anomaly", ("value",))
    assert parse_portfolio_name("r_value_sq") == ("square", ("value",))
    assert cube_name("value") == "r_value_cu"
    assert parse_portfolio_name("r_value_cu") == ("cube", ("value",))
    assert parse_portfolio_name("r_mom12_x_value") == ("interaction", ("mom12", "value"))


def test_bad_names_are_rejected():
    with pytest.raises(ValueError):
        portfolio_name("Value")
    with pytest.raises(ValueError):
        portfolio_name("book_to_market")
    with pytest.raises(ValueError):
        interaction_name("value", "value")
    with pytest.raises(ValueError, match="alphabetical"):
        parse_portfolio_name("r_value_x_mom12")


def test_file_path_convention(tmp_path):
    path = returns_table_path("anom50", "own", "daily", data_dir=tmp_path)
    assert path == tmp_path / "returns_anom50_own_daily.parquet"
    with pytest.raises(ValueError):
        returns_table_path("anom51", "own", data_dir=tmp_path)
    with pytest.raises(ValueError):
        returns_table_path("anom50", "theirs", data_dir=tmp_path)


def test_save_and_load_roundtrip(tmp_path):
    table = toy_table()
    path = save_returns_table(table, returns_table_path("anom50", "ref", data_dir=tmp_path))
    loaded = load_returns_table(path)
    pd.testing.assert_frame_equal(loaded, table, check_freq=False)


def test_save_refuses_an_invalid_table(tmp_path):
    with pytest.raises(ValueError):
        save_returns_table(toy_table().drop(columns="rme"), tmp_path / "x.parquet")
    assert not (tmp_path / "x.parquet").exists()


def test_complete_cases_drops_dates_with_a_missing_portfolio():
    table = toy_table()
    table.iloc[3, table.columns.get_loc("r_value")] = np.nan
    table.iloc[7, table.columns.get_loc("rme")] = np.nan  # rme is not a portfolio
    out = complete_cases(table)
    assert len(out) == len(table) - 1
    assert table.index[3] not in out.index and table.index[7] in out.index


def test_from_date_column_converts_the_reference_loader_layout():
    frame = toy_table(with_mkt_rf=False).reset_index()
    table = from_date_column(frame.sample(frac=1, random_state=1))
    assert table.index.name == "date" and table.index.is_monotonic_increasing


def test_a_single_return_above_100_percent_only_warns_because_it_can_be_legitimate():
    table = toy_table()
    table.iloc[3, table.columns.get_loc("r_value_sq")] = 1.5  # an extreme but plausible concentrated-portfolio day
    with pytest.warns(UserWarning, match="exceeds 100%"):
        validate_returns_table(table)


def test_complete_cases_can_also_require_the_market_return():
    table = toy_table()
    table.iloc[7, table.columns.get_loc("rme")] = np.nan
    table.iloc[7, table.columns.get_loc("mkt")] = np.nan
    assert table.index[7] in complete_cases(table).index  # default keeps it (the authors' rule)
    strict = complete_cases(table, include_market=True)
    assert table.index[7] not in strict.index and len(strict) == len(table) - 1
