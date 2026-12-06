# Returns-Table Format

Every set of portfolio returns in this project (the authors' posted portfolios
and the ones we build from CRSP and Compustat) uses one format, the *returns
table*. The data-building code writes it; the estimator, the validation checks,
and the report read it. The code is in `src/returns_table.py`.

## Schema

| Part | Rule |
|------|------|
| Index | `date`: sorted, unique `DatetimeIndex` of daily trading days |
| Units | Decimal simple returns (0.01 = 1%) |
| `rme` | Required. Market excess return (CRSP value-weighted minus risk-free) |
| `mkt`, `rf` | Optional. If both are present, `rme == mkt - rf` is enforced |
| Portfolios | One float column per portfolio, named `r_<name>`; missing = NaN |

Estimators use complete cases (dates with no missing portfolio return), as the
authors' code does (`complete_cases`).

## Naming

- Anomaly portfolio: `r_<anomaly>`, using the authors' short names
  (`r_value`, `r_mom12`, `r_indrrevlv`).
- Square: `r_<anomaly>_sq`.
- Interaction: `r_<a>_x_<b>` with `a`, `b` in alphabetical order.
- Anomaly names are lower-case letters and digits only (no underscores).

## Files

`returns_<set>_<tier>_<freq>.parquet` in the data directory.

- `set`: `anom50`, `anom50inter` (1,375 interaction and power portfolios),
  `wfr80`, `wfr80inter`
- `tier`: `ref` (authors' data) or `own` (our build)
- `freq`: `daily`

Example: `returns_anom50_own_daily.parquet`.

## Checks

`validate_returns_table` rejects tables with an unsorted or duplicated index,
a missing `rme`, non-float or infinite returns, empty portfolio columns, returns
above 100% or market volatility that suggests percent units, or an `rme` that
does not equal `mkt - rf`. `save_returns_table` refuses to write an invalid
table, and `load_returns_table` validates on read.
