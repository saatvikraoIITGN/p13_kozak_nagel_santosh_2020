"""Tests for the Table 4 replication, on synthetic data with known answers."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import scs_estimator as se
import table_4 as t4
from reference_portfolios import load_author_anomaly_portfolios
from returns_table import from_date_column

BENCHMARK = Path(__file__).resolve().parents[1] / "_data" / "kozak" / "managed_portfolios_anom_d_50.csv"
FACTORS_DIR = BENCHMARK.parent


def synthetic(n_assets=12, years=("2000-01-03", "2008-12-31"), seed=0):
    """A returns table with a real SDF (mean = Sigma b) and matching Fama-French style factors."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(*years, name="date")
    n = len(dates)
    loadings = rng.normal(size=(n_assets, n_assets)) * np.linspace(1, 0.1, n_assets)
    sigma = loadings @ loadings.T * 1e-5 + np.eye(n_assets) * 1e-6
    b_true = np.zeros(n_assets)
    b_true[:3] = [3000.0, -2000.0, 1500.0]
    returns = sigma @ b_true + rng.normal(size=(n, n_assets)) @ np.linalg.cholesky(sigma).T
    market = rng.normal(0.0003, 0.01, n)
    table = pd.DataFrame(returns + np.outer(market, rng.normal(0.5, 0.3, n_assets)), index=dates,
                         columns=[f"r_a{i}" for i in range(n_assets)])
    table.insert(0, "rme", market)
    factors = pd.DataFrame(rng.normal(0, 0.005, (n, 5)), index=dates, columns=t4.FACTOR_NAMES)
    factors["mktrf"], factors["rf"] = market, 0.0001
    return table, factors


def test_ols_alpha_recovers_a_known_intercept_and_matches_the_textbook_standard_error():
    rng = np.random.default_rng(1)
    x = rng.normal(size=2000)
    y = 0.002 + 1.5 * x + rng.normal(0, 0.01, 2000)
    alpha, error = t4.ols_alpha(y, x)
    assert alpha == pytest.approx(0.002, abs=4 * error)
    design = np.column_stack([np.ones(2000), x])
    beta = np.linalg.lstsq(design, y, rcond=None)[0]
    s2 = np.sum((y - design @ beta) ** 2) / 1998
    assert error == pytest.approx(np.sqrt(s2 * np.linalg.inv(design.T @ design)[0, 0]))


def test_capm_alpha_is_the_mean_with_the_usual_standard_error_of_a_mean():
    y = np.random.default_rng(2).normal(0.001, 0.01, 500)
    alpha, error = t4.ols_alpha(y)
    assert alpha == pytest.approx(y.mean()) and error == pytest.approx(y.std(ddof=1) / np.sqrt(500))


def test_annualization_and_unregularized_weights():
    assert t4.annualize_percent(0.0001) == pytest.approx(2.52)
    factors = np.random.default_rng(3).normal(0.0005, 0.01, (400, 3))
    w = t4.unregularized_mve_weights(factors)
    np.testing.assert_allclose(np.cov(factors, rowvar=False) @ w, factors.mean(axis=0), atol=1e-12)


def test_french_factors_are_read_converted_from_percent_and_joined(tmp_path):
    (tmp_path / "F-F_Research_Data_5_Factors_2x3_daily.csv").write_text(
        "Date,Mkt-RF,SMB,HML,RMW,CMA,RF\n2000/01/03,-1.0,0.5,0.2,0.1,-0.1,0.02\n2000/01/04,2.0,0.0,0.1,0.2,0.3,0.02\n"
    )
    (tmp_path / "F-F_Momentum_Factor_daily.csv").write_text("Date,Mom   \n2000/01/03,0.4\n2000/01/04,-0.2\n")
    f = t4.load_french_factors(tmp_path)
    assert list(f.columns) == ["mktrf", "smb", "hml", "rmw", "cma", "rf", "umd"]
    assert f.loc["2000-01-03", "mktrf"] == pytest.approx(-0.01) and f.loc["2000-01-04", "umd"] == pytest.approx(-0.002)


def test_sparse_coefficients_have_exactly_the_requested_number_of_active_factors():
    table, _ = synthetic()
    resid, _ = se.demarket(table.filter(like="r_").to_numpy(), table["rme"].to_numpy())
    b, kappa = t4.sparse_coefficients(resid, n_factors=5)
    assert np.count_nonzero(b) == 5 and kappa > 0


def test_row_has_four_benchmarks_and_the_mve_portfolio_has_the_markets_volatility():
    table, factors = synthetic()
    row, details = t4.table_4_row(table, factors, train_end="2004-12-31", test_start="2005-01-01", test_end="2008-12-31")
    assert set(row) == {"CAPM", "FF 6-factor", "Char.-sparse", "PC-sparse"}
    assert all(np.isfinite(a) and e > 0 for a, e in row.values())
    test_market = table.loc[details["mve"].index, "rme"]
    assert details["mve"].std(ddof=1) == pytest.approx(test_market.std(ddof=1))
    capm_alpha, capm_se = row["CAPM"]
    assert capm_alpha == pytest.approx(t4.annualize_percent(details["mve"].mean()))


def test_estimates_use_only_the_training_sample_so_withheld_data_cannot_leak_in():
    table, factors = synthetic()
    kwargs = dict(train_end="2004-12-31", test_start="2005-01-01", test_end="2008-12-31")
    _, base = t4.table_4_row(table, factors, **kwargs)
    altered = table.copy()
    altered.loc["2005-01-01":, [c for c in altered if c.startswith("r_")]] *= 10.0  # the withheld sample changes
    _, changed = t4.table_4_row(altered, factors, **kwargs)
    # everything estimated from data (kappas) is identical; only the out-of-sample evaluation differs
    for key in ("kappa_l2", "kappa_char_sparse", "kappa_pc_sparse", "n_train"):
        assert base[key] == changed[key]


def test_comparison_applies_the_preset_tolerances_in_paper_standard_errors():
    paper = {b: (10.0, 4.0) for b in t4.TABLE_4_BENCHMARKS}
    close = {b: (10.0 + 0.3, 4.0 * 1.04) for b in t4.TABLE_4_BENCHMARKS}  # 0.075 SE and 4% off
    assert t4.compare_table_4_row(close, paper)["passed"].all()
    far_alpha = dict(close, CAPM=(10.0 + 0.5, 4.0))  # 0.125 SE off
    far_se = dict(close, **{"PC-sparse": (10.0, 4.0 * 1.06)})  # 6% off
    assert not t4.compare_table_4_row(far_alpha, paper).set_index("benchmark").loc["CAPM", "passed"]
    assert not t4.compare_table_4_row(far_se, paper).set_index("benchmark").loc["PC-sparse", "passed"]


def test_tex_caption_names_cells_outside_tolerance_and_the_missing_rows():
    paper = t4.PAPER_ROW_50_ANOMALIES
    row = {b: paper[b] for b in t4.TABLE_4_BENCHMARKS}
    row["FF 6-factor"] = (8.02, 4.88)
    cmp = t4.compare_table_4_row(row, paper)
    tex = t4.table_4_tex(cmp, {})
    assert "3 of 4 cells" in tex and "FF 6-factor cell is 8.02 against the paper's 8.71" in tex
    assert "WFR" in tex and "\\begin{tabular}" in tex


@pytest.mark.skipif(not BENCHMARK.is_file(), reason="Needs the authors' files in _data/kozak (doit pull:kozak).")
def test_reference_data_reproduces_the_first_row_of_table_4(tmp_path):
    table = from_date_column(load_author_anomaly_portfolios(BENCHMARK))
    comparison, details = t4.build_table_4_outputs(table, t4.load_french_factors(FACTORS_DIR), tmp_path)
    cells = comparison.set_index("benchmark")
    for name in ("CAPM", "Char.-sparse", "PC-sparse"):  # these three cells match the paper to the printed digit
        assert cells.loc[name, "passed"], cells.loc[name]
        assert cells.loc[name, "alpha_gap_in_paper_se"] < 0.01
    ff6 = cells.loc["FF 6-factor"]  # documented deviation: outside the 0.10 tolerance, but close
    assert not ff6["passed"] and 0.10 < ff6["alpha_gap_in_paper_se"] < 0.25
    assert (tmp_path / "table_4_replication.tex").is_file() and (tmp_path / "table_4_replication.csv").is_file()
