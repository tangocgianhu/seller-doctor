"""Prescription: turn a diagnosis into a concrete, owned plan for each seller.

The playbook (config/playbook.yaml) holds several options per root cause, each
with conditions. For every flagged seller we pick the first option whose
conditions hold, list the others as alternatives, and add a quick "bridge"
action where one applies. Money at stake and priority are computed per seller.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

DEFAULT_PLAYBOOK = Path(__file__).resolve().parents[1] / "config" / "playbook.yaml"

# signal behind each cause, and which direction is "worse"
CAUSE_SIGNAL = {
    "price_gap": ("price_gap", +1),
    "stock_out": ("oos_rate", +1),
    "campaign_dropoff": ("campaign_rate", -1),
    "slow_delivery": ("ship_days", +1),
    "rating_decline": ("rating", -1),
}


def load_playbook(path: str | Path = DEFAULT_PLAYBOOK) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def worsening(row, cause: str) -> float:
    """How far the cause's signal moved the wrong way since baseline (0 for 'unclear')."""
    if cause not in CAUSE_SIGNAL:
        return 0.0
    sig, sign = CAUSE_SIGNAL[cause]
    return float(sign * (getattr(row, f"now_{sig}") - getattr(row, f"base_{sig}")))


def fits(when: dict, ctx: dict) -> bool:
    if "segment_in" in when and ctx["segment"] not in when["segment_in"]:
        return False
    if "state_in" in when and ctx["state"] not in when["state_in"]:
        return False
    if "min_worsening" in when and ctx["worsening"] < when["min_worsening"]:
        return False
    if "max_worsening" in when and ctx["worsening"] > when["max_worsening"]:
        return False
    if "min_base_gmv_wk" in when and ctx["base_gmv_wk"] < when["min_base_gmv_wk"]:
        return False
    if "max_oos_now" in when and ctx.get("oos_now", 0.0) > when["max_oos_now"]:
        return False
    if when.get("traffic_led") and not (ctx.get("traffic", 0.0) <= -0.10 and ctx.get("conversion", 0.0) >= -0.05):
        return False  # paid traffic only helps when the leak is traffic and conversion is intact
    return True


def choose(entry: dict, ctx: dict) -> tuple[dict, list[dict], dict | None]:
    """Return (recommended option, alternatives, bridge or None)."""
    main = [o for o in entry["options"] if o.get("role") != "bridge"]
    bridges = [o for o in entry["options"] if o.get("role") == "bridge"]
    pick = next(o for o in main if fits(o.get("when", {}), ctx))  # last option has no conditions
    alts = [dict(o, fits=fits(o.get("when", {}), ctx)) for o in main if o is not pick]
    bridge = next((o for o in bridges if fits(o.get("when", {}), ctx)), None)
    return pick, alts, bridge


def prescribe(flagged: pd.DataFrame, playbook: dict) -> pd.DataFrame:
    """One row per flagged seller with the chosen plan, money at stake and priority.

    gmv_at_stake_m   lost GMV per 4 weeks vs. the seller's own baseline (VND m)
    recoverable_m    at-stake x the chosen option's planning recovery share
    priority         recoverable per unit of effort
    """
    rows = []
    for r in flagged.itertuples():
        cause = r.primary_cause
        entry = playbook[cause]
        ctx = dict(
            segment=getattr(r, "seller_tier", ""),
            state=getattr(r, "tier", ""),
            worsening=worsening(r, cause) if hasattr(r, "now_price_gap") else 0.0,
            base_gmv_wk=float(r.gmv_base_wk),
            oos_now=float(getattr(r, "now_oos_rate", 0.0)),
            traffic=float(getattr(r, "traffic", 0.0)),
            conversion=float(getattr(r, "conversion", 0.0)),
        )
        pick, alts, bridge = choose(entry, ctx)
        gap = max(r.gmv_base_wk - r.gmv_recent_wk, 0) * 4
        rec = gap * pick["expected_recovery"]
        rows.append(
            dict(
                seller_id=r.seller_id,
                option_id=pick["id"],
                action=pick["name"],
                why=pick["why"],
                owner=entry["owner"],
                effort=pick["effort"],
                seller_commits=pick["seller_commits"],
                platform_provides=pick["platform_provides"],
                first_step=pick["first_step"],
                kpi=entry["kpi"],
                bridge=bridge["name"] if bridge else "",
                bridge_step=bridge["first_step"] if bridge else "",
                alternatives=[
                    dict(id=a["id"], name=a["name"], effort=a["effort"], fits=a["fits"], why=a["why"],
                         recoverable_m=round(gap * a["expected_recovery"], 1))
                    for a in alts
                ],
                secondary_cause=getattr(r, "secondary_cause", ""),
                worsening=round(ctx["worsening"], 4),
                gmv_at_stake_m=round(gap, 1),
                recoverable_m=round(rec, 1),
                priority=round(rec / pick["effort"], 1),
            )
        )
    return pd.DataFrame(rows).sort_values("priority", ascending=False).reset_index(drop=True)


def flat(plan: pd.DataFrame) -> pd.DataFrame:
    """CSV-friendly copy: alternatives as a readable string."""
    out = plan.copy()
    out["alternatives"] = out.alternatives.map(lambda xs: " | ".join(a["name"] for a in xs))
    return out
