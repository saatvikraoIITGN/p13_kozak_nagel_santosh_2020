"""Specification of the extension: fixed vs rolling shrinkage (kappa).

DATA ONLY. Fixed BEFORE any extension results are computed, so that the
README "Extension" agreement can be graded as delivered. Changing a value after
results exist needs a PR that explains why the change is not motivated by the
results.

Design (see README "Extension"):
- Fixed: kappa chosen once by cross-validation on the baseline training sample
  (the paper's approach) and held constant.
- Rolling: kappa re-chosen by cross-validation at every re-estimation date
  using only data available before that date.
- Both are evaluated out of sample on the same dates with the same metrics.

The values below were CONFIRMED on 2026-12-06 (issue #55) and are frozen: they were fixed
before any extension result was computed, and any later change needs a PR that explains
why it is not motivated by a result.

Portfolio set: changed on 2026-12-09 (issue #61, updated decision) from the 35
anomalies built at the time to the full 50 own-built anomalies, once all 50
existed (#73). The reason is data availability: the 50 match the paper's set.
No extension result on the 50 had been computed when the change was made; the
earlier 35-anomaly run (#67) is reported as a sensitivity check. Every other
value is unchanged since 2026-12-06.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ExtensionSpec:
    """Design parameters of the fixed vs rolling shrinkage comparison.

    Attributes
    ----------
    fixed_quantity
        What the fixed arm holds constant: "kappa" (root expected max squared
        Sharpe ratio) or "gamma" (gamma = tau / (kappa^2 T) moves with tr(Sigma),
        so the two differ when volatility spikes).
    robustness_fixed_quantity
        The other quantity, reported as a robustness arm.
    baseline_train_end
        Last date of the sample used to pick the fixed kappa.
    reestimation_months
        Months between kappa re-estimations in the rolling approach.
    window_type
        "expanding" (all data to date) or "rolling" (fixed-length window).
    rolling_window_months
        Window length when window_type is "rolling"; None if expanding.
    covid_start, covid_end
        Main evaluation window (COVID-19 crash and recovery).
    comparison_windows
        Other named evaluation windows used for contrast.
    metrics
        Out-of-sample metrics reported for both approaches.
    win_rule
        How one approach is declared better than the other.
    n_portfolios
        Number of anomaly portfolios the returns table must contain.
    """

    fixed_quantity: str
    robustness_fixed_quantity: str
    baseline_train_end: datetime
    reestimation_months: int
    window_type: str
    rolling_window_months: int | None
    covid_start: datetime
    covid_end: datetime
    comparison_windows: dict
    metrics: tuple
    win_rule: str
    n_portfolios: int


EXTENSION = ExtensionSpec(
    fixed_quantity="kappa",
    robustness_fixed_quantity="gamma",
    baseline_train_end=datetime(2014, 12, 31),
    reestimation_months=1,
    window_type="expanding",
    rolling_window_months=None,
    covid_start=datetime(2020, 1, 1),
    covid_end=datetime(2021, 12, 31),
    comparison_windows={
        "pre_covid": (datetime(2015, 1, 1), datetime(2019, 12, 31)),
        "post_covid": (datetime(2022, 1, 1), datetime(2025, 12, 31)),
    },
    metrics=("oos_r2", "oos_sharpe"),
    win_rule=(
        "Rolling beats fixed in a window if it has higher OOS R^2 and higher "
        "OOS Sharpe; any other outcome is reported as no clear improvement."
    ),
    n_portfolios=50,
)
