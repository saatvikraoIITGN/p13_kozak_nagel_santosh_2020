"""Internal-consistency checks on the hand-transcribed values in paper_values.

These tests do not compare against our results. They check that the
transcribed numbers satisfy properties the paper itself implies, which
catches many typos (swapped digits, dropped rows, wrong sign column). They do
not replace a second person checking every value against the PDF.
"""

import math

import pytest

import paper_values as pv
from replication_tolerances import OWN_BUILD, REFERENCE

FACTOR_TABLES = {
    "TABLE_1A": pv.TABLE_1A,
    "TABLE_1B": pv.TABLE_1B,
    "TABLE_3A": pv.TABLE_3A,
    "TABLE_3B": pv.TABLE_3B,
}


@pytest.mark.parametrize("name", FACTOR_TABLES)
def test_factor_tables_have_11_rows_with_unique_labels(name):
    """Each factor table lists 11 factors, each once."""
    rows = FACTOR_TABLES[name]
    assert len(rows) == 11
    labels = [label for label, _, _ in rows]
    assert len(set(labels)) == len(labels)


@pytest.mark.parametrize("name", FACTOR_TABLES)
def test_factor_tables_sorted_by_descending_abs_t(name):
    """Captions: 'Coefficients are sorted descending on their absolute
    t-statistic values.'"""
    tstats = [t for _, _, t in FACTOR_TABLES[name]]
    assert all(t >= 0 for t in tstats), "t-stats are stored as absolute values"
    assert tstats == sorted(tstats, reverse=True)


@pytest.mark.parametrize("name", FACTOR_TABLES)
def test_coefficients_nonzero_and_smaller_than_t(name):
    """|b| > 0 for every listed factor, and every listed |t| exceeds |b|.

    The second property holds because each listed coefficient's standard
    error is well below 1 in the paper's units. A violation would most
    likely mean the b and t columns were swapped.
    """
    for label, b, t in FACTOR_TABLES[name]:
        assert b != 0, label
        assert t > abs(b), label


def test_table_1a_t_to_b_ratio_is_roughly_constant():
    """In Table 1a, |t|/|b| is about 4.0 in every row (3.53/0.88, 1.94/0.48,
    ..., 0.91/0.23). With heavy shrinkage, the posterior SE in Eq. (23) is
    close to 1/sqrt(gamma*T) for every raw factor, so the ratio is nearly
    constant. A row far from 4 is likely a transcription error. The band
    allows for the 2-decimal rounding of small coefficients."""
    for label, b, t in pv.TABLE_1A:
        assert 3.7 <= t / abs(b) <= 4.3, label


def test_table_1b_pc1_has_largest_t_to_b_ratio():
    """In PC space the posterior SE of PC j is 1/sqrt(T(d_j + gamma)), so
    |t|/|b| = sqrt(T(d_j + gamma)) is largest for the highest-variance PC.
    PC1 is in Table 1b, so it must have the largest ratio."""
    ratios = {pc: t / abs(b) for pc, b, t in pv.TABLE_1B}
    assert max(ratios, key=ratios.get) == 1


def test_table_1b_t_to_b_ratio_has_common_floor():
    """|t|/|b| = sqrt(T(d_j + gamma)) >= sqrt(T*gamma) for every PC, and the
    same kappa (hence gamma*T) is used for Table 1a, where the ratio is ~4.
    So no Table 1b row can sit far below 4. The 3.5 floor leaves room for
    2-decimal rounding of small coefficients (e.g., 0.56/0.15 = 3.73)."""
    for pc, b, t in pv.TABLE_1B:
        assert t / abs(b) >= 3.5, f"PC {pc}"


def test_table_4_shape():
    """Table 4 has 3 SDF factor sets x 4 benchmarks, positive SEs."""
    assert len(pv.TABLE_4) == 3
    for row in pv.TABLE_4.values():
        assert list(row) == pv.TABLE_4_BENCHMARKS
        for alpha, se in row.values():
            assert se > 0
            assert alpha > 0  # every alpha in Table 4 is positive


def test_table_4_capm_se_equal_across_rows():
    """The CAPM benchmark is a zero return, so the alpha is the mean of the
    MVE return. All MVE returns are scaled to the market's SD over the same
    OOS window, so the SE of the mean is identical across rows (5.26)."""
    capm_ses = {row["CAPM"][1] for row in pv.TABLE_4.values()}
    assert capm_ses == {5.26}


def test_table_4_pc_sparse_alpha_is_smallest_in_each_row():
    """Section 5: the PC-sparse benchmark 'performs uniformly better' than
    characteristics-sparse models, i.e., leaves the smallest alpha."""
    for name, row in pv.TABLE_4.items():
        alphas = {bench: alpha for bench, (alpha, _) in row.items()}
        assert min(alphas, key=alphas.get) == "PC-sparse", name


def test_optimal_kappa_ordering():
    """Section 4.2.2: WFR's optimal kappa (~1) is 'much higher than in the
    anomalies data set' (~0.30)."""
    k = pv.OPTIMAL_KAPPA
    assert 0 < k["FF25"] < k["50 anomaly portfolios"] < k["80 WFR portfolios"]


@pytest.mark.parametrize("tol", [REFERENCE, OWN_BUILD])
def test_tolerances_are_sane(tol):
    """Tolerances are positive and the overlap requirement is feasible."""
    assert tol.coef_abs > 0 and tol.tstat_abs > 0
    assert 1 <= tol.top_factor_overlap <= 11
    assert tol.log_kappa_abs > 0 and tol.oos_r2_abs > 0
    assert tol.alpha_abs_in_paper_se > 0 and tol.alpha_se_rel > 0


def test_reference_tier_is_stricter_than_own_build():
    """Running on the authors' posted data must be held to a tighter
    standard than our independent data build."""
    assert REFERENCE.coef_abs < OWN_BUILD.coef_abs
    assert REFERENCE.tstat_abs < OWN_BUILD.tstat_abs
    assert REFERENCE.top_factor_overlap > OWN_BUILD.top_factor_overlap
    assert REFERENCE.log_kappa_abs < OWN_BUILD.log_kappa_abs
    assert REFERENCE.oos_r2_abs < OWN_BUILD.oos_r2_abs
    assert REFERENCE.alpha_abs_in_paper_se < OWN_BUILD.alpha_abs_in_paper_se
    assert REFERENCE.alpha_se_rel < OWN_BUILD.alpha_se_rel
    assert math.isclose(REFERENCE.log_kappa_abs, math.log(1.10), abs_tol=1e-3)
    assert math.isclose(OWN_BUILD.log_kappa_abs, math.log(1.5), abs_tol=1e-3)
