"""Tests for the update through 2025, on synthetic data and with generated text checked."""

import numpy as np
import pandas as pd
import pytest

import update_through_2025 as up
from paper_values import TABLE_4

PERIODS = [("2005-2008 (paper window)", "2005-01-01", "2008-12-31"), ("2009-2010 (after)", "2009-01-01", "2010-12-31"),
           ("2005-2010 (whole)", "2005-01-01", "2010-12-31")]
SAMPLES = [("1995-2008", "1995-01-01", "2008-12-31"), ("1995-2010", "1995-01-01", "2010-12-31")]


def world(n_assets=10, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("1995-01-02", "2010-12-31", name="date")
    n = len(dates)
    loadings = rng.normal(size=(n_assets, n_assets)) * np.linspace(1, 0.1, n_assets)
    sigma = loadings @ loadings.T * 1e-5 + np.eye(n_assets) * 1e-6
    b = np.zeros(n_assets); b[:3] = [3000.0, -2000.0, 1500.0]
    returns = sigma @ b + rng.normal(size=(n, n_assets)) @ np.linalg.cholesky(sigma).T
    market = rng.normal(0.0003, 0.01, n)
    table = pd.DataFrame(returns, index=dates, columns=[f"r_a{i}" for i in range(n_assets)])
    table.insert(0, "rme", market)
    factors = pd.DataFrame(rng.normal(0, 0.005, (n, 5)), index=dates, columns=["smb", "hml", "rmw", "cma", "umd"])
    factors["mktrf"], factors["rf"] = market, 0.0001
    return table, factors


def test_table_4_update_has_one_row_per_window_and_benchmark_with_the_right_sample_sizes():
    table, factors = world()
    out = up.update_table_4(table, factors, periods=PERIODS)
    assert len(out) == len(PERIODS) * 4
    assert set(out["benchmark"]) == {"CAPM", "FF 6-factor", "Char.-sparse", "PC-sparse"}
    days = out.groupby("period")["n_days"].first()
    for label, start, end in PERIODS:
        assert days[label] == len(table.loc[start:end])
    assert np.allclose(out["t_stat"], out["alpha"] / out["se"])


def test_the_whole_window_is_covered_by_its_two_parts():
    table, factors = world()
    out = up.update_table_4(table, factors, periods=PERIODS).groupby("period")["n_days"].first()
    assert out["2005-2010 (whole)"] == out["2005-2008 (paper window)"] + out["2009-2010 (after)"]


def test_re_estimation_reports_kappa_peak_r2_and_a_ranked_top_list():
    table, _ = world()
    summaries, tops = up.re_estimate(table, samples=SAMPLES, n_top=5)
    assert list(summaries["sample"]) == ["1995-2008", "1995-2010"]
    assert (summaries["kappa"] > 0).all() and (summaries["days"] > 3000).all()
    assert len(tops) == 10 and set(tops["rank"]) == {1, 2, 3, 4, 5}
    assert tops.groupby("sample")["abs_t"].apply(lambda s: s.is_monotonic_decreasing).all()


def test_top_factor_overlap_counts_shared_portfolios():
    tops = pd.DataFrame({"sample": ["a"] * 3 + ["b"] * 3, "portfolio": ["x", "y", "z", "x", "y", "w"]})
    assert up.top_factor_overlap(tops, "a", "b") == (2, 3)


@pytest.mark.parametrize("alpha, t, word", [(5.0, 3.0, "positive and statistically significant"),
                                            (5.0, 1.0, "positive but not statistically distinguishable"),
                                            (-1.0, -0.5, "not positive")])
def test_the_verdict_wording_follows_the_sign_and_the_t_statistic(alpha, t, word):
    assert up._verdict(alpha, t).startswith(word)


def fake_t4(after_capm=(12.0, 7.0), pc_after=1.6, char_after=7.8):
    rows = []
    for period, alpha_by in [("2005-2017 (paper)", {"CAPM": (14.0, 5.0), "FF 6-factor": (7.0, 4.0), "Char.-sparse": (9.0, 4.0), "PC-sparse": (4.0, 2.0)}),
                             ("2018-2025 (after)", {"CAPM": after_capm, "FF 6-factor": (7.0, 3.5), "Char.-sparse": (char_after, 4.0), "PC-sparse": (pc_after, 1.7)})]:
        for bench, (a, e) in alpha_by.items():
            rows.append({"period": period, "benchmark": bench, "alpha": a, "se": e, "t_stat": a / e, "n_days": 100})
    return pd.DataFrame(rows)


def test_the_summary_text_changes_with_the_numbers_it_describes():
    summaries = pd.DataFrame({"sample": ["1973-2017", "1973-2025"], "days": [1, 2], "kappa": [0.31, 0.36], "peak_oos_r2": [0.30, 0.39]})
    tops = pd.DataFrame({"sample": ["1973-2017"] * 2 + ["1973-2025"] * 2, "portfolio": ["a", "b", "a", "c"]})
    significant = up.update_summary(fake_t4(after_capm=(12.0, 3.0)), summaries, tops)
    weak = up.update_summary(fake_t4(after_capm=(12.0, 7.0)), summaries, tops)
    assert "positive and statistically significant" in significant.split("2018-2025")[1][:120]
    assert "not statistically distinguishable" in weak.split("2018-2025")[1][:160]
    assert "is smaller than the characteristic-sparse" in weak
    reversed_order = up.update_summary(fake_t4(pc_after=9.0, char_after=2.0), summaries, tops)
    assert "is not smaller than the characteristic-sparse" in reversed_order
    assert "from 0.31 to 0.36" in weak and "1 of the 2 largest factors" in weak


def test_table_caption_quotes_the_papers_row_from_paper_values_not_from_typed_numbers(monkeypatch):
    tex = up.update_table_4_tex(fake_t4())
    for benchmark, (alpha, _) in TABLE_4["50 anomaly portfolios"].items():
        assert f"{alpha:.2f}" in tex
    patched = {"50 anomaly portfolios": {b: (99.0, 1.0) for b in TABLE_4["50 anomaly portfolios"]}}
    monkeypatch.setattr(up, "TABLE_4", patched)
    assert "99.00" in up.update_table_4_tex(fake_t4())


def test_outputs_are_written_and_the_summary_file_matches_the_generated_text(tmp_path):
    table, factors = world()
    t4_table, summaries, tops, summary = up.build_update_outputs(table, factors, tmp_path, PERIODS, SAMPLES)
    for name in ["update_table_4.csv", "update_table_4.tex", "update_table_1_summary.csv",
                 "update_table_1_top_factors.csv", "update_table_1.tex", "update_summary.txt"]:
        assert (tmp_path / name).is_file()
    assert (tmp_path / "update_summary.txt").read_text().strip() == summary
    assert "\\begin{tabular}" in (tmp_path / "update_table_1.tex").read_text()
