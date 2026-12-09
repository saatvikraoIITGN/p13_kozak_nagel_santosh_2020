"""Share issuance and security age characteristics."""

import numpy as np
import pandas as pd

IMPLEMENTED = ["nissa", "nissm", "age"]


def share_issuance(shares):
    """Calculate annual and monthly share issuance characteristics."""
    s = shares.copy()

    s["date"] = s["date"] + pd.offsets.MonthEnd(0)

    s["adjusted_shares"] = (
        s["shrout"] * s["mthcumfacshr"]
    )

    s["adjusted_shares"] = s["adjusted_shares"].where(
        s["adjusted_shares"] > 0
    )

    lagged = s[[
        "permno", "date", "adjusted_shares"
    ]].copy()

    lagged["date"] += pd.offsets.MonthEnd(12)

    lagged = lagged.rename(columns={
        "adjusted_shares": "shares_lag12"
    })

    s = s.merge(
        lagged, on=["permno", "date"],
        how="left", validate="one_to_one"
    )

    current = s["adjusted_shares"]
    previous = s["shares_lag12"]

    changed = ~np.isclose(
        current.astype(float),
        previous.astype(float),
        rtol=1e-10, atol=0
    )

    s["nissm"] = (previous / current).where(changed)

    annual = s.loc[s["date"].dt.month == 6].copy()

    annual["nissa"] = (
        annual["adjusted_shares"]
        / annual["shares_lag12"]
    ).where(changed[annual.index])

    annual["year"] = annual["date"].dt.year

    s["year"] = (
        s["date"].dt.year
        - (s["date"].dt.month < 6).astype(int)
    )

    s = s.merge(
        annual[["permno", "year", "nissa"]],
        on=["permno", "year"],
        how="left", validate="many_to_one"
    )

    return s.set_index(
        ["date", "permno"]
    )[["nissa", "nissm"]].sort_index()


def security_age(index, listing):
    """Calculate log of one plus months since CRSP listing."""
    s = index.to_frame(index=False)

    s = s.merge(
        listing, on="permno",
        how="left", validate="many_to_one"
    )

    months = (
        (s["date"].dt.year
         - s["listing_date"].dt.year) * 12
        + s["date"].dt.month
        - s["listing_date"].dt.month
    )

    s["age"] = np.log1p(months.where(months >= 0))

    return s.set_index(
        ["date", "permno"]
    )["age"].reindex(index)


def share_characteristics(shares, listing):
    """Combine issuance and age characteristics."""
    result = share_issuance(shares)

    result["age"] = security_age(
        result.index, listing
    )

    return result[IMPLEMENTED]
