"""Diagnosis: why is this seller slipping?

Two layers.

1. Driver tree. GMV = sessions x conversion x basket size, so the log change
   between a baseline window and a recent window splits exactly into three
   additive parts. No residual, no ordering problem.

2. Operational drivers. Within-seller regressions (seller fixed effects) on
   pre-scoring weeks estimate how much each operational signal moves traffic,
   conversion and basket size. Coefficient x observed change gives each
   signal's contribution. The biggest negative contribution is the primary
   root cause.

Sellers are only compared with themselves, so a large Mall seller and a small
Preferred+ seller are never pooled into one funnel.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .triage import BASELINE

SIGNALS = ["price_gap", "oos_rate", "campaign_rate", "ship_days", "rating"]
CAUSE_OF_SIGNAL = {
    "price_gap": "price_gap",
    "oos_rate": "stock_out",
    "campaign_rate": "campaign_dropoff",
    "ship_days": "slow_delivery",
    "rating": "rating_decline",
}
CAUSE_LABEL = {
    "price_gap": "Price gap vs. rivals",
    "stock_out": "Stock-outs on top SKUs",
    "campaign_dropoff": "Dropped out of campaigns",
    "slow_delivery": "Slower delivery",
    "rating_decline": "Rating decline",
    "unclear": "No single driver",
}
# which signals plausibly enter which leg of the driver tree
LEG_SIGNALS = {
    "traffic": ["price_gap", "campaign_rate", "rating"],
    "conversion": ["price_gap", "oos_rate", "campaign_rate", "ship_days", "rating"],
    "basket": ["oos_rate"],
}


def _within(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    return df[cols] - df.groupby("seller_id")[cols].transform("mean")


def fit_elasticities(adj: pd.DataFrame, upto_week: int) -> dict[str, pd.Series]:
    """Seller fixed-effects OLS per leg, using weeks <= upto_week only."""
    d = adj[(adj.week <= upto_week) & (adj.orders > 0)].copy()
    d["traffic"] = np.log(d["sessions_adj"])
    d["conversion"] = np.log(d["orders"] / d["sessions"])
    d["basket"] = np.log(d["gmv"] / d["orders"])
    coefs = {}
    for leg, sig in LEG_SIGNALS.items():
        y = _within(d, [leg])[leg]
        X = _within(d, sig)
        m = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": d["seller_id"].factorize()[0]})
        coefs[leg] = m.params
    return coefs


def decompose(adj: pd.DataFrame, recent: tuple[int, int]) -> pd.DataFrame:
    """Exact log-change split of adjusted GMV into traffic, conversion and basket."""
    def agg(g):
        s = g["sessions_adj"].sum()
        o = g["orders"].sum() * (g["sessions_adj"].sum() / g["sessions"].sum())
        v = g["gmv_adj"].sum()
        return pd.Series(dict(sessions=s, orders=o, gmv=v))

    b = adj[adj.week.between(*BASELINE)].groupby("seller_id").apply(agg, include_groups=False)
    r = adj[adj.week.between(*recent)].groupby("seller_id").apply(agg, include_groups=False)
    nb = BASELINE[1] - BASELINE[0] + 1
    nr = recent[1] - recent[0] + 1
    b, r = b / nb, r / nr  # weekly averages
    out = pd.DataFrame(index=b.index)
    out["gmv_base_wk"] = b["gmv"]
    out["gmv_recent_wk"] = r["gmv"]
    out["traffic"] = np.log(r["sessions"] / b["sessions"])
    out["conversion"] = np.log((r["orders"] / r["sessions"]) / (b["orders"] / b["sessions"]))
    out["basket"] = np.log((r["gmv"] / r["orders"]) / (b["gmv"] / b["orders"]))
    out["total"] = out[["traffic", "conversion", "basket"]].sum(axis=1)
    return out.replace([np.inf, -np.inf], np.nan).fillna(0)


def attribute(adj: pd.DataFrame, coefs: dict[str, pd.Series], recent: tuple[int, int]) -> pd.DataFrame:
    """Contribution of each operational signal to the log GMV change."""
    b = adj[adj.week.between(*BASELINE)].groupby("seller_id")[SIGNALS].mean()
    r = adj[adj.week.between(*recent)].groupby("seller_id")[SIGNALS].mean()
    delta = r - b
    contrib = pd.DataFrame(0.0, index=delta.index, columns=SIGNALS)
    for leg, params in coefs.items():
        for sig, beta in params.items():
            contrib[sig] += beta * delta[sig]
    return contrib


def diagnose(adj: pd.DataFrame, score_week: int, min_effect: float = 0.08) -> pd.DataFrame:
    recent = (score_week - 3, score_week)
    coefs = fit_elasticities(adj, upto_week=score_week)
    tree = decompose(adj, recent)
    contrib = attribute(adj, coefs, recent)
    contrib.columns = [f"c_{c}" for c in contrib.columns]
    out = tree.join(contrib)
    cols = [f"c_{s}" for s in SIGNALS]
    worst = out[cols].idxmin(axis=1).str.removeprefix("c_")
    worst_val = out[cols].min(axis=1)
    out["primary_cause"] = np.where(worst_val < -min_effect, worst.map(CAUSE_OF_SIGNAL), "unclear")
    out["explained"] = out[cols].sum(axis=1)
    out["unexplained"] = out["total"] - out["explained"]
    return out.reset_index()
