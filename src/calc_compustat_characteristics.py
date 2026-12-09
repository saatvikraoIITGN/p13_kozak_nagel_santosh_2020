"""Anomaly characteristics built from Compustat annual accounting data.

Formulas follow the authors' own documentation of the 50 anomalies
(https://serhiykozak.com/data/anom_doc.pdf); characteristics are used as
defined, long the high values. Inputs come from ``calc_compustat_panel.py``:
a frame ``x`` on (formation date, permno) with the current fiscal-year items
(Compustat names, $ millions), their prior-year values (``<item>_l1``),
``at_l2``, book equity ``be`` and December market equity ``me_dec`` ($ millions).

Conventions: a ratio is missing if its denominator is missing or not positive;
core inputs missing means the characteristic is missing; secondary balance-sheet
items (deferred and "other" lines) that are missing are treated as zero, as in
the standard definitions. ``_l1`` is the fiscal year before the current one.

Implemented here: value, prof, valprof (with the rank-sum helper), fscore,
debtiss, repurch, accruals, growth, aturnover, gmargins, divp, ep, cfp, noa,
inv, invcap, igrowth, sgrowth, lev, roaa, roea, sp, gltnoa, valmom, valmomprof.

Missing-value rule (validated against the authors' posted portfolios): the indicator-type
characteristics (``debtiss``, ``repurch``, ``fscore``) treat a missing input as "no", the
natural result of a boolean comparison. Treating missing as "drop the stock" instead gave
correlations of -0.87 (``debtiss``), 0.87 (``repurch``) and 0.59 (``fscore``); this rule gives
0.96, 0.95 and 0.82. The authors' printed formula for ``debtiss`` (``1[DLTISS <= 0]``) is
correct as written.

Known gaps, documented rather than hidden: ``noa``, ``gltnoa``, ``valprof`` and ``divp`` do not
reproduce the authors' portfolios (correlations 0.13, 0.59, 0.75, 0.77) with the formulas in
their documentation; see the own-build comparison in the report.
"""

import pandas as pd


def ratio(numerator, denominator):
    """Numerator over denominator, missing unless the denominator is positive."""
    return numerator / denominator.where(denominator > 0)


def _zero(series):
    """Missing secondary items count as zero."""
    return series.fillna(0.0)


def value(x):
    """Book-to-market: BE / ME (ME of the same December)."""
    return ratio(x["be"], x["me_dec"])


def prof(x):
    """Gross profitability: GP / AT."""
    return ratio(x["gp"], x["at"])


def gmargins(x):
    """Gross margins: GP / SALE."""
    return ratio(x["gp"], x["sale"])


def aturnover(x):
    """Asset turnover: SALE / AT."""
    return ratio(x["sale"], x["at"])


def growth(x):
    """Asset growth: AT / AT_{-12}."""
    return ratio(x["at"], x["at_l1"])


def sgrowth(x):
    """Sales growth: SALE / SALE_{-12}."""
    return ratio(x["sale"], x["sale_l1"])


def igrowth(x):
    """Investment growth: CAPX / CAPX_{-12}."""
    return ratio(x["capx"], x["capx_l1"])


def invcap(x):
    """Investment to capital: CAPX / PPENT."""
    return ratio(x["capx"], x["ppent"])


def lev(x):
    """Market leverage: AT / ME."""
    return ratio(x["at"], x["me_dec"])


def roaa(x):
    """Return on assets (annual): IB / AT."""
    return ratio(x["ib"], x["at"])


def roea(x):
    """Return on book equity (annual): IB / BE."""
    return ratio(x["ib"], x["be"])


def sp(x):
    """Sales to price: SALE / ME."""
    return ratio(x["sale"], x["me_dec"])


def divp(x):
    """Dividend yield: total dividends (DVT) / ME."""
    return ratio(x["dvt"], x["me_dec"])


def ep(x):
    """Earnings to price: IB / ME."""
    return ratio(x["ib"], x["me_dec"])


def cfp(x):
    """Cash flow to price: (IB + DP) / ME."""
    return ratio(x["ib"] + x["dp"], x["me_dec"])


def noa(x):
    """Net operating assets: ((AT - CHE) - (AT - DLC - DLTT - MIB - PSTK - CEQ)) / AT_{-12}."""
    operating = x["at"] - x["che"]
    financing = x["at"] - _zero(x["dlc"]) - _zero(x["dltt"]) - _zero(x["mib"]) - _zero(x["pstk"]) - x["ceq"]
    return ratio(operating - financing, x["at_l1"])


def inv(x):
    """Investment: (change in PPEGT + change in INVT) / AT_{-12}."""
    change = (x["ppegt"] - x["ppegt_l1"]) + (_zero(x["invt"]) - _zero(x["invt_l1"]))
    return ratio(change, x["at_l1"])


def accruals(x):
    """Sloan accruals: change in (ACT - CHE - LCT + DLC + TXP) less change in DP, over mean AT."""
    change = (
        (x["act"] - x["act_l1"])
        - (x["che"] - x["che_l1"])
        - (x["lct"] - x["lct_l1"])
        + (_zero(x["dlc"]) - _zero(x["dlc_l1"]))
        + (_zero(x["txp"]) - _zero(x["txp_l1"]))
        - (x["dp"] - x["dp_l1"])
    )
    return ratio(change, (x["at"] + x["at_l1"]) / 2.0)


def _noa_level(x, suffix):
    """(RECT + INVT + ACO + PPENT + INTAN + AO - AP - LCO - LO) / AT for a fiscal year."""
    parts = [f"{c}{suffix}" for c in ("rect", "invt", "aco", "ppent", "intan", "ao", "ap", "lco", "lo")]
    rect, invt, aco, ppent, intan, ao, ap, lco, lo = (_zero(x[p]) for p in parts)
    return ratio(rect + invt + aco + ppent + intan + ao - ap - lco - lo, x[f"at{suffix}"])


def gltnoa(x):
    """Growth in long-term NOA: change in NOA minus accruals (Fairfield et al.)."""
    grnoa = _noa_level(x, "") - _noa_level(x, "_l1")
    z = _zero
    acc_change = (
        (z(x["rect"]) - z(x["rect_l1"]))
        + (z(x["invt"]) - z(x["invt_l1"]))
        + (z(x["aco"]) - z(x["aco_l1"]))
        - (z(x["ap"]) - z(x["ap_l1"]))
        - (z(x["lco"]) - z(x["lco_l1"]))
        - x["dp"]
    )
    acc = ratio(acc_change, (x["at"] + x["at_l1"]) / 2.0)
    return grnoa - acc


def debtiss(x):
    """1 if NO long-term debt was issued, else 0: the authors' ``1[DLTISS <= 0]``.

    A missing ``dltis`` counts as no issuance (the comparison is false for a missing
    value, so the stock is in the "no issuance" group), which is how the authors'
    posted portfolio behaves (correlation 0.96 with ours; 0.87 if missing is dropped).
    """
    return (~(x["dltis"] > 0)).astype(float)


def repurch(x):
    """1 if common or preferred shares were repurchased (PRSTKC > 0), else 0; missing is 0."""
    return (x["prstkc"] > 0).astype(float)


def fscore(x):
    """Piotroski's F-score: the number of nine signals that hold (0 to 9).

    A signal whose inputs are missing does not hold (scores 0), as with any boolean
    comparison; so before 1988, when cash flow from operations is not reported, the
    two cash-flow signals score 0 and the score is a count out of seven. The score is
    missing only when the firm has no total assets.
    """
    roa = ratio(x["ib"], x["at_l1"])
    roa_prev = ratio(x["ib_l1"], x["at_l2"])
    dta = ratio(x["dltt"], x["at"])
    dta_prev = ratio(x["dltt_l1"], x["at_l1"])
    atl = ratio(x["act"], x["lct"])
    atl_prev = ratio(x["act_l1"], x["lct_l1"])
    gm = 1.0 - ratio(x["cogs"], x["revt"])
    gm_prev = 1.0 - ratio(x["cogs_l1"], x["revt_l1"])
    ato = ratio(x["revt"], x["at"])
    ato_prev = ratio(x["revt_l1"], x["at_l1"])
    signals = [
        x["ib"] > 0,
        roa - roa_prev > 0,
        x["oancf"] > 0,
        x["oancf"] > x["ib"],
        (dta - dta_prev < 0) | (x["dltt"] == 0) | (x["dltt_l1"] == 0),
        atl - atl_prev > 0,
        (x["sstk"] - x["prstkc"]) <= 0,
        gm - gm_prev > 0,
        ato - ato_prev > 0,
    ]
    return sum(signal.astype(float) for signal in signals).where(x["at"].notna())


ANNUAL = [
    "value", "prof", "fscore", "debtiss", "repurch", "accruals", "growth", "aturnover", "gmargins",
    "divp", "ep", "cfp", "noa", "inv", "invcap", "igrowth", "sgrowth", "lev", "roaa", "roea", "sp", "gltnoa",
]
RANK_SUMS = ["valprof", "valmom", "valmomprof"]
IMPLEMENTED = ANNUAL + RANK_SUMS

_FUNCTIONS = {
    "value": value, "prof": prof, "fscore": fscore, "debtiss": debtiss, "repurch": repurch,
    "accruals": accruals, "growth": growth, "aturnover": aturnover, "gmargins": gmargins,
    "divp": divp, "ep": ep, "cfp": cfp, "noa": noa, "inv": inv, "invcap": invcap,
    "igrowth": igrowth, "sgrowth": sgrowth, "lev": lev, "roaa": roaa, "roea": roea,
    "sp": sp, "gltnoa": gltnoa,
}


def cross_sectional_rank(series):
    """Rank of each value among its formation date's stocks, divided by ``n + 1``."""
    ranks = series.groupby(level="date").rank(method="average")
    counts = series.groupby(level="date").transform("count")
    return ranks / (counts + 1.0)


def rank_sums(chars, mom=None):
    """Sums of cross-sectional ranks: valprof, and (given ``mom``) valmom and valmomprof.

    ``chars`` has ``value`` and ``prof`` on (date, permno); ``mom`` is the
    6-month momentum characteristic on the same index. A sum is missing unless
    every component is.
    """
    r_value, r_prof = cross_sectional_rank(chars["value"]), cross_sectional_rank(chars["prof"])
    out = pd.DataFrame({"valprof": r_value + r_prof})
    if mom is not None:
        r_mom = cross_sectional_rank(mom)
        out["valmom"] = r_value + r_mom
        out["valmomprof"] = r_value + r_prof + r_mom
    return out


def annual_characteristics(x, mom=None):
    """All implemented Compustat-annual characteristics on ``x``'s index.

    ``mom`` (6-month momentum on the same index) is needed for the momentum
    rank sums; without it ``valmom`` and ``valmomprof`` are omitted.
    """
    chars = pd.DataFrame({name: _FUNCTIONS[name](x) for name in ANNUAL}, index=x.index)
    return pd.concat([chars, rank_sums(chars, mom)], axis=1)
