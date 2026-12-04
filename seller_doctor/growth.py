"""Growth mode: where can a healthy seller grow, and what would it be worth?

Triage and diagnosis are defensive: they find sellers losing GMV. A key-account
team also has to grow sellers that are fine. Growth mode compares each stable
seller with the top quartile of its peers (same category and segment) on the
five operational levers and sizes the GMV upside with the same within-seller
elasticities used in diagnosis. Each seller gets one play, on its biggest
lever, planned to close half of the gap to the peer top quartile; the
upside of closing every gap is reported separately as headroom.

The upside is an association, not a causal estimate, so each play is meant to
start as a pilot measured against a holdout, exactly like the recovery plans.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .diagnose import SIGNALS

DEFAULT_PLAYS = Path(__file__).resolve().parents[1] / "config" / "growth_plays.yaml"
# +1 = higher is better, -1 = lower is better
DIRECTION = {"price_gap": -1, "oos_rate": -1, "campaign_rate": +1, "ship_days": -1, "rating": +1}
MAX_GAIN = np.log(1.6)  # cap on the full-headroom figure so one outlier gap cannot dominate
CLOSURE = 0.5           # planning assumption: a play closes half of the gap on its lever


def load_plays(path: str | Path = DEFAULT_PLAYS) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def peer_targets(board: pd.DataFrame, q: float = 0.75) -> pd.DataFrame:
    """Top-quartile level of each lever within category x segment peers."""
    out = {}
    for sig, d in DIRECTION.items():
        col = f"now_{sig}"
        qq = q if d > 0 else 1 - q
        out[sig] = board.groupby(["category", "seller_tier"])[col].quantile(qq)
    return pd.DataFrame(out)


def headroom(board: pd.DataFrame, elasticity: pd.Series, plays: dict, states=("Stable",)) -> pd.DataFrame:
    """Lever-level and total GMV upside for sellers in `states`."""
    tgt = peer_targets(board)
    rows = []
    for r in board[board.tier.isin(states)].itertuples():
        t = tgt.loc[(r.category, r.seller_tier)]
        levers = {}
        for sig, d in DIRECTION.items():
            now = getattr(r, f"now_{sig}")
            gap = (t[sig] - now) * d          # > 0 means the seller trails its peers
            gain = max(elasticity[sig] * (t[sig] - now), 0.0) if gap > 0 else 0.0
            levers[sig] = dict(now=float(now), target=float(t[sig]), gain=float(gain))
        full = min(sum(v["gain"] for v in levers.values()), MAX_GAIN)
        top = max(levers, key=lambda k: levers[k]["gain"])
        plan_gain = CLOSURE * min(levers[top]["gain"], MAX_GAIN)
        upside = float(r.gmv_recent_wk) * np.expm1(plan_gain) * 4
        p = _variant(plays[top], r)
        rows.append(
            dict(
                seller_id=r.seller_id,
                category=r.category,
                seller_tier=r.seller_tier,
                gmv_now_wk=round(float(r.gmv_recent_wk), 1),
                headroom_pct=round(float(np.expm1(full)), 4),
                upside_pct=round(float(np.expm1(plan_gain)), 4),
                upside_4w_m=round(upside, 1),
                top_lever=top,
                play=p["play"],
                owner=p["owner"],
                effort=p["effort"],
                seller_commits=p["seller_commits"],
                platform_provides=p["platform_provides"],
                first_step=p["first_step"],
                kpi=p["kpi"],
                priority=round(upside / p["effort"], 1),
                levers=levers,
            )
        )
    out = pd.DataFrame(rows)
    return out.sort_values("upside_4w_m", ascending=False).reset_index(drop=True)


def _variant(play: dict, r) -> dict:
    """A lever can have variants for specific sellers, e.g. a Brand Day for large flagship stores."""
    for v in play.get("variants", []):
        w = v.get("when", {})
        if "segment_in" in w and r.seller_tier not in w["segment_in"]:
            continue
        if "min_gmv_now_wk" in w and float(r.gmv_recent_wk) < w["min_gmv_now_wk"]:
            continue
        return {**play, **{k: x for k, x in v.items() if k != "when"}}
    return play


def flat(g: pd.DataFrame) -> pd.DataFrame:
    out = g.drop(columns="levers").copy()
    for sig in SIGNALS:
        out[f"{sig}_now"] = g.levers.map(lambda L: round(L[sig]["now"], 4))
        out[f"{sig}_peer_top_quartile"] = g.levers.map(lambda L: round(L[sig]["target"], 4))
    return out
