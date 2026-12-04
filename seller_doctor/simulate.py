"""Synthetic seller panel.

Generates a weekly panel for a portfolio of strategic sellers on a
marketplace. GMV is built bottom-up as sessions x conversion x basket size,
and each of those is driven by operational signals a key-account team can
actually act on (price gap vs. the cheapest competing listing, stock-outs,
campaign participation, delivery time, rating).

A share of sellers receives one planted "root cause" shock part-way through
the year. Because the cause is planted, the diagnosis step can be scored
against ground truth. Nothing in this file is real marketplace data.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

CATEGORIES = {
    # name: (median weekly sessions, base conversion, base AOV in VND '000)
    "Beauty": (5200, 0.034, 310),
    "Electronics": (3900, 0.016, 1450),
    "Fashion": (6800, 0.027, 260),
    "Home & Living": (3100, 0.024, 420),
    "Mom & Baby": (2700, 0.038, 380),
}
TIERS = {"Mall Flagship": 2.6, "Mall Official": 1.6, "Preferred+": 1.0}

ROOT_CAUSES = [
    "price_gap",
    "stock_out",
    "campaign_dropoff",
    "slow_delivery",
    "rating_decline",
]


@dataclass
class SimConfig:
    n_sellers: int = 600
    n_weeks: int = 60
    shock_share: float = 0.42
    shock_window: tuple[int, int] = (18, 50)
    treat_week: int = 42          # week the playbook goes live for treated sellers
    signal_recovery: float = 0.85  # share of the cause signal's drift a treated seller reverses
    score_week: int = 40          # "today" for triage + diagnosis
    true_recovery: float = 0.55   # share of the shock a playbook action reverses
    seed: int = 7


def _season(weeks: np.ndarray) -> np.ndarray:
    """Mild yearly cycle plus double-day campaign peaks (e.g. 6.6, 9.9, 11.11, 12.12)."""
    base = 1 + 0.06 * np.sin(2 * np.pi * (weeks - 8) / 52)
    peaks = np.zeros_like(weeks, dtype=float)
    for w in (10, 23, 36, 45, 50):
        peaks += 0.32 * np.exp(-0.5 * ((weeks - w) / 0.6) ** 2)
    return base + peaks


def simulate(cfg: SimConfig | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (sellers, weekly) dataframes."""
    cfg = cfg or SimConfig()
    rng = np.random.default_rng(cfg.seed)
    weeks = np.arange(1, cfg.n_weeks + 1)
    season = _season(weeks)

    cats = rng.choice(list(CATEGORIES), size=cfg.n_sellers, p=[0.24, 0.18, 0.26, 0.17, 0.15])
    tiers = rng.choice(list(TIERS), size=cfg.n_sellers, p=[0.15, 0.35, 0.50])

    sellers = []
    rows = []
    for i in range(cfg.n_sellers):
        cat, tier = cats[i], tiers[i]
        s_med, c_base, a_base = CATEGORIES[cat]
        s0 = s_med * TIERS[tier] * rng.lognormal(0, 0.45)
        c0 = c_base * rng.lognormal(0, 0.18)
        a0 = a_base * rng.lognormal(0, 0.15)

        # baseline operating levels
        price_gap0 = rng.normal(0.01, 0.03)
        oos0 = rng.beta(1.2, 30)
        camp0 = rng.uniform(0.55, 0.95)
        ship0 = rng.normal(2.6, 0.35)
        rating0 = np.clip(rng.normal(4.82, 0.07), 4.5, 5.0)

        shocked = rng.random() < cfg.shock_share
        cause = rng.choice(ROOT_CAUSES, p=[0.27, 0.22, 0.21, 0.16, 0.14]) if shocked else "none"
        onset = int(rng.integers(*cfg.shock_window)) if shocked else -1
        severity = rng.uniform(0.7, 1.3) if shocked else 0.0
        # treatment assigned at random among sellers that will be flagged; resolved later
        sellers.append(
            dict(
                seller_id=f"S{i + 1:04d}",
                category=cat,
                tier=tier,
                true_cause=cause,
                shock_onset=onset,
                shock_severity=round(severity, 3),
                base_sessions=s0,
                base_cr=c0,
                base_aov=a0,
            )
        )

        ramp = np.zeros(cfg.n_weeks)
        if shocked:
            ramp = np.clip((weeks - onset + 1) / 6, 0, 1) * severity

        price_gap = price_gap0 + rng.normal(0, 0.012, cfg.n_weeks)
        oos = np.clip(oos0 + rng.normal(0, 0.01, cfg.n_weeks), 0, 0.9)
        camp = np.clip(camp0 + rng.normal(0, 0.05, cfg.n_weeks), 0, 1)
        ship = ship0 + rng.normal(0, 0.15, cfg.n_weeks)
        rating = np.clip(rating0 + rng.normal(0, 0.015, cfg.n_weeks), 3.5, 5.0)

        if cause == "price_gap":
            price_gap = price_gap + 0.08 * ramp
        elif cause == "stock_out":
            oos = np.clip(oos + 0.22 * ramp, 0, 0.9)
        elif cause == "campaign_dropoff":
            camp = np.clip(camp - 0.6 * ramp, 0, 1)
        elif cause == "slow_delivery":
            ship = ship + 2.6 * ramp
        elif cause == "rating_decline":
            rating = np.clip(rating - 0.24 * ramp, 3.5, 5.0)

        sessions = (
            s0
            * season
            * np.exp(-2.2 * np.clip(price_gap, 0, None))
            * (0.45 + 0.85 * camp)
            * np.exp(-0.9 * (4.8 - rating).clip(0))
            * rng.lognormal(0, 0.07, cfg.n_weeks)
        )
        cr = (
            c0
            * np.exp(-4.5 * price_gap)
            * (1 - 1.4 * oos).clip(0.05)
            * np.exp(-0.17 * (ship - 2.6))
            * np.exp(-1.6 * (4.8 - rating))
            * rng.lognormal(0, 0.06, cfg.n_weeks)
        )
        aov = a0 * (1 - 0.6 * oos) * rng.lognormal(0, 0.05, cfg.n_weeks)
        orders = rng.poisson(np.maximum(sessions * cr, 0.1))
        gmv = orders * aov / 1000  # VND million

        rows.append(
            pd.DataFrame(
                dict(
                    seller_id=f"S{i + 1:04d}",
                    week=weeks,
                    sessions=np.round(sessions).astype(int),
                    orders=orders,
                    gmv=gmv,
                    price_gap=price_gap,
                    oos_rate=oos,
                    campaign_rate=camp,
                    ship_days=ship,
                    rating=rating,
                )
            )
        )

    return pd.DataFrame(sellers), pd.concat(rows, ignore_index=True)


CAUSE_SIGNAL_COL = {"price_gap": "price_gap", "stock_out": "oos_rate", "campaign_dropoff": "campaign_rate",
                    "slow_delivery": "ship_days", "rating_decline": "rating"}


def apply_playbook(
    sellers: pd.DataFrame,
    weekly: pd.DataFrame,
    treated_ids: set[str],
    cfg: SimConfig | None = None,
) -> pd.DataFrame:
    """Re-simulate post-launch weeks for treated sellers with part of the shock reversed.

    Used only to give the follow-up step a known, planted effect to recover.
    The operational signal behind the cause also moves back towards baseline,
    so the KPI a KAM would track has something to show. The control group is
    left untouched.
    """
    cfg = cfg or SimConfig()
    rng = np.random.default_rng(cfg.seed + 1)
    out = weekly.copy()
    for sid in sorted(treated_ids):  # sorted so the random draws do not depend on set order
        m = (out.seller_id == sid) & (out.week >= cfg.treat_week)
        s = sellers.loc[sellers.seller_id == sid].iloc[0]
        if s.true_cause == "none":
            continue
        # recovery ramps in over three weeks
        w = out.loc[m, "week"].to_numpy()
        k = cfg.true_recovery * np.clip((w - cfg.treat_week + 1) / 3, 0, 1)
        base = out.loc[(out.seller_id == sid) & (out.week.between(5, 16))]
        target = base["gmv"].mean() * _season(w) / _season(np.arange(5, 17)).mean()
        cur = out.loc[m, "gmv"].to_numpy()
        lift = np.maximum(target - cur, 0) * k
        out.loc[m, "gmv"] = cur + lift * rng.lognormal(0, 0.05, len(w))
        sig = CAUSE_SIGNAL_COL.get(s.true_cause)
        if sig:
            b = base[sig].mean()
            ks = cfg.signal_recovery * np.clip((w - cfg.treat_week + 1) / 3, 0, 1)
            cur_s = out.loc[m, sig].to_numpy()
            out.loc[m, sig] = cur_s + (b - cur_s) * ks
    return out
