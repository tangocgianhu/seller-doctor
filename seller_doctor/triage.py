"""Triage: who is about to slip?

A landmark Cox model. At several landmark weeks we take a snapshot of each
seller's last four weeks against their own baseline, then ask how long until a
sustained GMV decline. Stacking landmarks gives many snapshots per seller, so
standard errors are clustered by seller.

Decline event: three consecutive weeks with seasonally adjusted GMV below 70%
of the seller's own baseline (weeks 5-16).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.utils import concordance_index

BASELINE = (5, 16)
HORIZON = 12
DROP = 0.70
FEATURES = [
    "traffic_drop",
    "price_gap_up",
    "oos_up",
    "campaign_down",
    "delivery_up",
    "rating_down",
]
# every feature is oriented so that a higher value means "worse"; units are
# chosen so a hazard ratio reads per business-meaningful step
FEATURE_LABELS = {
    "traffic_drop": "Traffic down 10%",
    "price_gap_up": "Price gap vs. cheapest rival +5 pts",
    "oos_up": "Top-SKU stock-out rate +10 pts",
    "campaign_down": "Campaign participation -10 pts",
    "delivery_up": "Delivery time +1 day",
    "rating_down": "Shop rating -0.1 star",
}


def seasonal_index(weekly: pd.DataFrame, sellers: pd.DataFrame, col: str = "gmv") -> pd.DataFrame:
    """Category x week index: median of each seller's value over its own baseline mean."""
    base = (
        weekly[weekly.week.between(*BASELINE)].groupby("seller_id")[col].mean().rename("base")
    )
    w = weekly.merge(base, on="seller_id").merge(sellers[["seller_id", "category"]], on="seller_id")
    w["ratio"] = w[col] / w["base"].replace(0, np.nan)
    return w.groupby(["category", "week"])["ratio"].median().rename(f"idx_{col}").reset_index()


def add_adjusted(weekly: pd.DataFrame, sellers: pd.DataFrame) -> pd.DataFrame:
    """Attach seasonally adjusted GMV/sessions and ratio-to-baseline."""
    w = weekly.merge(sellers[["seller_id", "category"]], on="seller_id")
    for col in ("gmv", "sessions"):
        w = w.merge(seasonal_index(weekly, sellers, col), on=["category", "week"])
        w[f"{col}_adj"] = w[col] / w[f"idx_{col}"]
    base = w[w.week.between(*BASELINE)].groupby("seller_id")["gmv_adj"].mean().rename("gmv_base")
    w = w.merge(base, on="seller_id")
    w["gmv_ratio"] = w["gmv_adj"] / w["gmv_base"]
    return w.sort_values(["seller_id", "week"]).reset_index(drop=True)


def decline_week(adj: pd.DataFrame) -> pd.Series:
    """First week at which a 3-week run below DROP completes (NaN if never)."""
    out = {}
    for sid, g in adj.groupby("seller_id"):
        g = g[g.week > BASELINE[1]]
        below = (g["gmv_ratio"] < DROP).astype(int)
        run = below.rolling(3).sum()
        hit = g.loc[run == 3, "week"]
        out[sid] = hit.iloc[0] if len(hit) else np.nan
    return pd.Series(out, name="decline_week")


def snapshot(adj: pd.DataFrame, landmark: int) -> pd.DataFrame:
    """Features from the four weeks before `landmark`, relative to baseline."""
    base = adj[adj.week.between(*BASELINE)].groupby("seller_id")
    recent = adj[adj.week.between(landmark - 4, landmark - 1)].groupby("seller_id")
    b, r = base.mean(numeric_only=True), recent.mean(numeric_only=True)
    f = pd.DataFrame(index=b.index)
    f["traffic_drop"] = -np.log(r["sessions_adj"] / b["sessions_adj"]) * 10
    f["price_gap_up"] = (r["price_gap"] - b["price_gap"]) * 20
    f["oos_up"] = (r["oos_rate"] - b["oos_rate"]) * 10
    f["campaign_down"] = -(r["campaign_rate"] - b["campaign_rate"]) * 10
    f["delivery_up"] = r["ship_days"] - b["ship_days"]
    f["rating_down"] = -(r["rating"] - b["rating"]) * 10
    f["landmark"] = landmark
    return f.reset_index()


def landmark_table(
    adj: pd.DataFrame, events: pd.Series, landmarks: list[int], cutoff: int
) -> pd.DataFrame:
    """Stack snapshots; outcome = weeks to decline, censored at horizon or data cutoff."""
    parts = []
    for L in landmarks:
        s = snapshot(adj, L)
        ev = s["seller_id"].map(events)
        s = s[~(ev < L)]  # already declined: not at risk
        ev = s["seller_id"].map(events)
        end = min(L + HORIZON, cutoff)
        happened = ev.notna() & (ev <= end)
        s["duration"] = np.where(happened, ev - L, end - L).clip(min=0.5)
        s["event"] = happened.astype(int)
        parts.append(s)
    return pd.concat(parts, ignore_index=True)


def fit(table: pd.DataFrame, penalizer: float = 0.01) -> CoxPHFitter:
    cph = CoxPHFitter(penalizer=penalizer)
    cph.fit(
        table[FEATURES + ["duration", "event", "seller_id"]],
        duration_col="duration",
        event_col="event",
        cluster_col="seller_id",
    )
    return cph


def risk_at_horizon(cph: CoxPHFitter, X: pd.DataFrame, horizon: int = HORIZON) -> np.ndarray:
    """Probability of a sustained decline within `horizon` weeks."""
    sf = cph.predict_survival_function(X[FEATURES], times=[horizon])
    return 1 - sf.T.iloc[:, 0].to_numpy()


def tier(p: np.ndarray) -> np.ndarray:
    return np.select([p >= 0.5, p >= 0.2], ["High", "Watch"], "Stable")


def holdout_concordance(cph: CoxPHFitter, test: pd.DataFrame) -> float:
    return concordance_index(
        test["duration"], -cph.predict_partial_hazard(test[FEATURES]), test["event"]
    )
