"""Check the FF25 outputs against Figure 2 using the public reference inputs."""

import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from clean_ff25 import DATA_DIR, FF25_FACTORS, FF25_PORTFOLIOS, prepare_ff25
from ff25_warmup import main, plot_figure_2b
from paper_values import FIGURE_VALUES, OPTIMAL_KAPPA
from replication_tolerances import REFERENCE
from scs_estimator import cross_validate_l2, pc_rotation

FIGURE_2A = "fig2a_l2_model_selection"
FIGURE_2B = "fig2b_sparsity"


@pytest.fixture
def output_dir(tmp_path, monkeypatch):
    """Generate the figures in a fresh directory for each test."""
    portfolio_file = DATA_DIR / FF25_PORTFOLIOS
    factor_file = DATA_DIR / FF25_FACTORS
    if not portfolio_file.is_file() or not factor_file.is_file():
        pytest.skip("Run doit pull:kozak to download the public FF25 inputs.")

    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    main()
    return tmp_path


def test_figure_2a_matches_paper(output_dir):
    # Check that both saved images are PNGs and that ChartBook can embed them.
    for figure_name in [FIGURE_2A, FIGURE_2B]:
        image_file = output_dir / f"{figure_name}.png"
        html_file = output_dir / f"{figure_name}.html"
        assert image_file.read_bytes().startswith(b"\x89PNG")
        assert "data:image/png;base64," in html_file.read_text(encoding="utf-8")

    # Find the kappa with the highest out-of-sample fit.
    l2_results = pd.read_parquet(output_dir / f"{FIGURE_2A}.parquet")
    best_row = l2_results["oos_r2"].idxmax()
    estimated_kappa = l2_results.loc[best_row, "kappa"]
    paper_kappa = OPTIMAL_KAPPA["FF25"]

    # The preregistered kappa tolerance measures distance on a log scale.
    log_kappa_error = abs(math.log(estimated_kappa / paper_kappa))
    assert log_kappa_error <= REFERENCE.log_kappa_abs

    estimated_r2 = l2_results.loc[best_row, "oos_r2"]
    paper_r2 = FIGURE_VALUES["fig2a_peak_oos_r2"]
    assert abs(estimated_r2 - paper_r2) <= REFERENCE.oos_r2_abs


def test_figure_2b_matches_paper(output_dir):
    sparsity_results = pd.read_parquet(output_dir / f"{FIGURE_2B}.parquet")
    points = sparsity_results.set_index("n_factors")
    assert list(points.index) == list(range(1, 26))

    # Compare the one- and two-factor fits with the values read from the paper.
    tolerance = REFERENCE.oos_r2_abs
    one_portfolio_error = abs(
        points.loc[1, "raw_r2"] - FIGURE_VALUES["fig2b_one_portfolio_oos_r2"]
    )
    assert one_portfolio_error <= tolerance

    two_portfolio_error = abs(
        points.loc[2, "raw_r2"] - FIGURE_VALUES["fig2b_two_portfolio_oos_r2"]
    )
    assert two_portfolio_error <= tolerance

    one_pc_error = abs(points.loc[1, "pc_r2"] - FIGURE_VALUES["fig2b_one_pc_oos_r2"])
    assert one_pc_error <= tolerance

    two_pc_error = abs(points.loc[2, "pc_r2"] - FIGURE_VALUES["fig2b_two_pc_oos_r2"])
    assert two_pc_error <= tolerance

    # The SMB/HML benchmark appears once, at two factors.
    benchmark_r2 = points.loc[2, "ff_r2"]
    paper_benchmark_r2 = FIGURE_VALUES["fig2b_ff_benchmark_oos_r2"]
    assert abs(benchmark_r2 - paper_benchmark_r2) <= tolerance
    benchmark_points = points["ff_r2"].dropna()
    assert list(benchmark_points.index) == [2]

    # Check that the plot puts its only X marker at the saved benchmark point.
    figure = plot_figure_2b(sparsity_results)
    x_markers = []
    for line in figure.axes[0].lines:
        if line.get_marker() == "x":
            x_markers.append(line)
    plt.close(figure)

    assert len(x_markers) == 1
    marker = x_markers[0]
    assert marker.get_xdata().tolist() == [2]
    assert marker.get_ydata().tolist() == [benchmark_r2]


def test_unrestricted_endpoint_matches_l2_in_both_bases(output_dir):
    l2_results = pd.read_parquet(output_dir / f"{FIGURE_2A}.parquet")
    sparsity_results = pd.read_parquet(output_dir / f"{FIGURE_2B}.parquet")

    # The last row uses all 25 factors and should match the best L2 model.
    endpoint = sparsity_results.iloc[-1]
    best_row = l2_results["oos_r2"].idxmax()
    best_l2 = l2_results.loc[best_row]
    assert endpoint["raw_r2"] == best_l2["oos_r2"]
    assert endpoint["raw_se"] == best_l2["oos_r2_se"]
    assert endpoint["raw_kappa"] == best_l2["kappa"]

    # Refit L2 in PC space and check the saved PC endpoint independently.
    prepared_data = prepare_ff25()
    portfolio_returns = prepared_data[0]
    rotation = pc_rotation(portfolio_returns)
    pc_returns = portfolio_returns @ rotation
    kappas = l2_results["kappa"].to_numpy()
    pc_cv = cross_validate_l2(pc_returns, kappas)
    best_pc_row = pc_cv.best_index

    assert endpoint["pc_kappa"] == pc_cv.best_kappa
    np.testing.assert_allclose(endpoint["pc_r2"], pc_cv.oos_r2[best_pc_row])
    np.testing.assert_allclose(endpoint["pc_se"], pc_cv.oos_r2_se[best_pc_row])
