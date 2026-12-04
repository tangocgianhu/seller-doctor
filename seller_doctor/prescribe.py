"""Prescription: turn a diagnosis into an owned, ranked action list."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

DEFAULT_PLAYBOOK = Path(__file__).resolve().parents[1] / "config" / "playbook.yaml"


def load_playbook(path: str | Path = DEFAULT_PLAYBOOK) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def prescribe(flagged: pd.DataFrame, playbook: dict) -> pd.DataFrame:
    """One row per flagged seller: action, owner, money at stake, priority.

    gmv_at_stake_m   lost GMV per 4 weeks vs. the seller's own baseline (VND m)
    recoverable_m    at-stake x the playbook's planning recovery share
    priority         recoverable per unit of effort
    """
    rows = []
    for r in flagged.itertuples():
        pb = playbook[r.primary_cause]
        gap = max(r.gmv_base_wk - r.gmv_recent_wk, 0) * 4
        rec = gap * pb["expected_recovery"]
        rows.append(
            dict(
                seller_id=r.seller_id,
                action=pb["action"],
                owner=pb["owner"],
                effort=pb["effort"],
                first_step=pb["first_step"],
                kpi=pb["kpi"],
                gmv_at_stake_m=round(gap, 1),
                recoverable_m=round(rec, 1),
                priority=round(rec / pb["effort"], 1),
            )
        )
    return pd.DataFrame(rows).sort_values("priority", ascending=False).reset_index(drop=True)
