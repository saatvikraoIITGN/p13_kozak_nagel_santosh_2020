"""Targeted tests for Table 3/4 drivers, WFR alignment, return lags, extraction and interaction counts.

All data are small synthetic frames; nothing is read from disk.
"""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import build_portfolios as bp
import build_table3_inputs as b3
import table_3
import table_4_own
from extract_base_portfolios import rescale_base
from paper_values import TABLE_3A, TABLE_3B
from pull_wfr import RATIOS
from replication_tolerances import OWN_BUILD
from returns_table import parse_portfolio_name, portfolio_columns


# ---------------------------------------------------------------- Table 3
def fake_fit(portfolios, coefs, ts):
    return SimpleNamespace(
        coefficients=pd.DataFrame({"portfolio": portfolios, "coefficient": coefs, "abs_t": np.abs(ts)})
    )


def test_table_3_verdict_fails_below_overlap_tolerance():
    paper_pcs = [pc for pc, _, _ in TABLE_3A]
    # Our top 11 contains only three of the paper's PC numbers.
    ours = [f"PC{p}" for p in paper_pcs[:3]] + [f"PC{900 + i}" for i in range(8)]
    fit = fake_fit(ours, [0.0] * 11, [3.0] * 11)
    comparison = table_3.compare_table_3(fit, "a")
    verdict = table_3.table_3_verdict(comparison)
    assert verdict["overlap"] == 3
    assert verdict["required_overlap"] == OWN_BUILD.top_factor_overlap
    assert verdict["overlap_passed"] is False
    assert "does NOT meet" in table_3.verdict_sentence(verdict)


def test_table_3_verdict_passes_when_overlap_is_met_and_ignores_sign():
    ours = [f"PC{pc}" for pc, _, _ in TABLE_3B]
    # Opposite signs but identical magnitudes: still within tolerance.
    fit = fake_fit(ours, [-b for _, b, _ in TABLE_3B], [t for _, _, t in TABLE_3B])
    comparison = table_3.compare_table_3(fit, "b")
    assert comparison.within_magnitude_tolerance.all()
    verdict = table_3.table_3_verdict(comparison)
    assert verdict["overlap"] == 11 and verdict["overlap_passed"] is True
    assert verdict["magnitude_matches"] == 11
    assert "meets" in table_3.verdict_sentence(verdict)


def test_estimate_table_3_restricts_window_and_drops_sparse_portfolios():
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("1973-06-01", "2018-03-30", name="date")
    n = len(dates)
    table = pd.DataFrame(rng.normal(0, 0.01, (n, 6)), index=dates,
                         columns=["rme", "r_a", "r_b", "r_c", "r_d", "r_sparse"])
    table["rf"] = 0.0
    table["mkt"] = table["rme"]
    table.loc[table.index[::3], "r_sparse"] = np.nan  # a third missing: dropped
    fit, clean = table_3.estimate_table_3(table, "a")
    assert clean.index.min() >= pd.Timestamp("1974-02-01")
    assert clean.index.max() <= pd.Timestamp("2017-12-31")
    assert "r_sparse" not in clean.columns
    assert clean.shape[1] == 5  # rme plus four portfolios


# ---------------------------------------------------------------- Table 4
def test_table_4_normalization_uses_training_rows_only():
    rng = np.random.default_rng(1)
    dates = pd.bdate_range("2000-01-03", "2010-12-31")
    table = pd.DataFrame({"rme": rng.normal(0, 0.01, len(dates)),
                          "r_a": rng.normal(0, 0.03, len(dates))}, index=dates)
    scaled = table_4_own.normalize_by_training(table, ["r_a"], "2004-12-31")
    train = scaled.loc[:"2004-12-31"]
    assert train["r_a"].std() == pytest.approx(train["rme"].std(), rel=1e-12)
    # Changing the test period must not change any scaled training value.
    changed = table.copy()
    changed.loc["2006":, "r_a"] *= 50
    again = table_4_own.normalize_by_training(changed, ["r_a"], "2004-12-31")
    pd.testing.assert_series_equal(again.loc[:"2004-12-31", "r_a"], train["r_a"])
    # The input is not modified.
    assert table["r_a"].std() > 0.02


# ---------------------------------------------------------------- WFR alignment
def wfr_row(permno, public_date, qdate="2000-03-31", adate="1999-12-31", **values):
    row = {"permno": permno, "public_date": public_date, "qdate": qdate, "adate": adate}
    row.update({r: np.nan for r in RATIOS})
    row.update(values)
    return row


def test_wfr_available_from_public_date_month_end_only():
    raw = pd.DataFrame([wfr_row(1, "2000-05-15", bm=1.5)])
    index = pd.MultiIndex.from_product(
        [pd.to_datetime(["2000-04-30", "2000-05-31", "2000-06-30"]), [1, 2]], names=["date", "permno"]
    )
    chars = b3.align_wfr(raw, index)
    assert "bm" in chars.columns and "pe_exi" not in chars.columns and "peexi" in chars.columns
    assert np.isnan(chars.loc[(pd.Timestamp("2000-04-30"), 1), "bm"])  # not yet public
    assert chars.loc[(pd.Timestamp("2000-05-31"), 1), "bm"] == 1.5
    assert np.isnan(chars.loc[(pd.Timestamp("2000-06-30"), 1), "bm"])  # no carry-forward
    assert chars.xs(2, level="permno").isna().all().all()  # other stock untouched


def test_wfr_latest_public_date_in_month_wins_and_inf_is_missing():
    raw = pd.DataFrame([
        wfr_row(1, "2000-05-03", bm=1.0, ps=np.inf),
        wfr_row(1, "2000-05-20", bm=2.0, ps=np.inf),
    ])
    index = pd.MultiIndex.from_tuples([(pd.Timestamp("2000-05-31"), 1)], names=["date", "permno"])
    chars = b3.align_wfr(raw, index)
    assert chars["bm"].iloc[0] == 2.0
    assert np.isnan(chars["ps"].iloc[0])


def test_wfr_conflicting_same_day_records_raise_and_excluded_ratios_are_dropped():
    raw = pd.DataFrame([wfr_row(1, "2000-05-20", bm=1.0), wfr_row(1, "2000-05-20", bm=2.0)])
    index = pd.MultiIndex.from_tuples([(pd.Timestamp("2000-05-31"), 1)], names=["date", "permno"])
    with pytest.raises(ValueError, match="Conflicting"):
        b3.align_wfr(raw, index)
    assert "pe_op_basic" not in b3.WFR_RATIOS and "pe_op_dil" not in b3.WFR_RATIOS
    assert len(b3.WFR_RATIOS) + 12 == 80


# ---------------------------------------------------------------- monthly return lags
def test_lagged_monthly_returns_match_calendar_months_and_respect_gaps():
    months = pd.to_datetime(["2000-01-31", "2000-02-29", "2000-04-30", "2000-05-31"])  # March missing
    panel = pd.DataFrame({"month": months, "permno": 1, "ret": [0.01, 0.02, 0.04, 0.05]})
    index = pd.MultiIndex.from_tuples([(pd.Timestamp("2000-05-31"), 1)], names=["date", "permno"])
    lags = b3.lagged_monthly_returns(panel, index)
    assert list(lags.columns) == [f"retlag{i}" for i in range(1, 13)]
    assert lags["retlag1"].iloc[0] == 0.05  # formation month itself
    assert lags["retlag2"].iloc[0] == 0.04
    assert np.isnan(lags["retlag3"].iloc[0])  # March has no row: not treated as consecutive
    assert lags["retlag4"].iloc[0] == 0.02
    assert lags["retlag5"].iloc[0] == 0.01
    assert np.isnan(lags["retlag6"].iloc[0])


def test_lagged_monthly_returns_do_not_mix_stocks():
    months = pd.to_datetime(["2000-01-31", "2000-02-29"] * 2)
    panel = pd.DataFrame({"month": months, "permno": [1, 1, 2, 2], "ret": [0.1, 0.2, 0.3, 0.4]})
    index = pd.MultiIndex.from_tuples(
        [(pd.Timestamp("2000-02-29"), 1), (pd.Timestamp("2000-02-29"), 2)], names=["date", "permno"]
    )
    lags = b3.lagged_monthly_returns(panel, index)
    assert lags["retlag1"].tolist() == [0.2, 0.4]
    assert lags["retlag2"].tolist() == [0.1, 0.3]


# ---------------------------------------------------------------- extraction
def test_rescale_base_keeps_only_base_columns_and_matches_market_volatility():
    rng = np.random.default_rng(2)
    dates = pd.bdate_range("2000-01-03", periods=300, name="date")
    table = pd.DataFrame({
        "rme": rng.normal(0, 0.01, 300), "rf": 0.0, "mkt": 0.0,
        "r_a": rng.normal(0, 0.05, 300), "r_b": rng.normal(0, 0.002, 300),
        "r_a_x_b": rng.normal(0, 0.01, 300), "r_a_sq": rng.normal(0, 0.01, 300),
    }, index=dates)
    cols = [c for c in portfolio_columns(table) if parse_portfolio_name(c)[0] == "anomaly"]
    assert cols == ["r_a", "r_b"]
    base = rescale_base(table, cols, (dates[0], dates[-1]))
    assert list(base.columns) == ["rme", "rf", "mkt", "r_a", "r_b"]
    for c in cols:
        assert base[c].std() == pytest.approx(base["rme"].std(), rel=1e-10)
    assert table["r_a"].std() > 0.04  # input untouched


# ---------------------------------------------------------------- interaction counts
def expected_count(n):
    return n + n * (n - 1) // 2 + n + n  # linear + pairs + squares + cubes


@pytest.mark.parametrize("n, total", [(3, 12), (50, 1375), (80, 3400)])
def test_interaction_portfolio_counts(n, total):
    assert expected_count(n) == total
    rng = np.random.default_rng(n)
    chars = pd.DataFrame(rng.normal(size=(12, n)), columns=[f"c{i:02d}" for i in range(n)])
    base = bp.characteristic_weights(chars)
    out = bp.interaction_weights(base)
    assert out.shape == (12, n * (n + 1) // 2 + n)
    assert out.shape[1] + n == total
    kinds = pd.Series([parse_portfolio_name(c)[0] for c in out.columns]).value_counts()
    assert kinds["square"] == n and kinds["cube"] == n
    assert kinds["interaction"] == n * (n - 1) // 2
    # Every built weight vector sums to zero with unit absolute weight.
    assert np.allclose(out.sum(), 0, atol=1e-9)
    assert np.allclose(out.abs().sum(), 1, atol=1e-9)


# ---------------------------------------------------------------- dependency on PR #63
def test_table_4_own_contract_with_table_4_module():
    """table_4_own needs these names from table_4 (PR #63); skipped until that PR is merged."""
    table_4 = pytest.importorskip("table_4", reason="src/table_4.py is provided by PR #63")
    for name in ("table_4_row", "load_french_factors", "compare_table_4_row"):
        assert callable(getattr(table_4, name))


# ---- render_table_3 refuses inputs that could misalign silently --------------------------------

def _write_table_3_inputs(path, n_paper=3, n_ours=3, ours_t=(3.0, 2.0, 1.0), in_top=(True, True, False)):
    import pandas as pd

    pd.DataFrame({"pc": [1, 2, 3][:n_paper], "paper_b": [0.1] * n_paper, "paper_abs_t": [3.5, 2.5, 1.5][:n_paper],
                  "in_top_11": list(in_top)[:n_paper]}).to_csv(path / "table_3a_comparison.csv", index=False)
    pd.DataFrame({"portfolio": ["PC1", "PC2", "PC9"][:n_ours], "coefficient": [0.1] * n_ours,
                  "abs_t": list(ours_t)[:n_ours]}).to_csv(path / "table_3a_estimated.csv", index=False)
    pd.DataFrame({"start": ["1974-02-01"], "end": ["2017-12-31"], "n_portfolios": [1375], "kappa": [0.5],
                  "overlap": [2], "required_overlap": [6], "overlap_passed": [False],
                  "magnitude_matches": [2]}).to_csv(path / "table_3a_metadata.csv", index=False)


def test_render_table_3_writes_a_table_when_the_inputs_line_up(tmp_path):
    import table_3

    _write_table_3_inputs(tmp_path)
    table_3.render_table_3(tmp_path, "a")
    assert "\\begin{tabular}{rlrrlrr}" in (tmp_path / "table_3a_replication.tex").read_text()


@pytest.mark.parametrize("kwargs, message", [
    (dict(n_ours=2, ours_t=(3.0, 2.0)), "estimated rows"),
    (dict(ours_t=(1.0, 2.0, 3.0)), "not ranked"),
    (dict(in_top=(True, False, False)), "in_top_11 disagrees"),
])
def test_render_table_3_refuses_misaligned_inputs(tmp_path, kwargs, message):
    import table_3

    _write_table_3_inputs(tmp_path, **kwargs)
    with pytest.raises(ValueError, match=message):
        table_3.render_table_3(tmp_path, "a")
