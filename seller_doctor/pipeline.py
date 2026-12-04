"""Run the full loop end to end: simulate -> triage -> diagnose -> prescribe -> follow up.

    python -m seller_doctor.pipeline

Writes data/, reports/ (tables, figures, summary) and demo/data.js.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import diagnose as D
from . import evaluate as E
from . import prescribe as P
from . import triage as T
from . import viz as V
from .simulate import SimConfig, apply_playbook, simulate

ROOT = Path(__file__).resolve().parents[1]
LANDMARKS = [20, 24, 28, 32, 36]
DID_WINDOW = (32, 59)
ASSIGN_SEED = 2


def run(cfg: SimConfig | None = None, out: Path = ROOT, make_figures: bool = True) -> dict:
    cfg = cfg or SimConfig()
    (out / "data").mkdir(exist_ok=True)
    fig_dir = out / "reports" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    # 1. data ---------------------------------------------------------------
    sellers, weekly = simulate(cfg)
    adj = T.add_adjusted(weekly, sellers)
    events = T.decline_week(adj)
    seen = adj[adj.week <= cfg.score_week]
    events_seen = events.where(events <= cfg.score_week)

    # 2. triage -------------------------------------------------------------
    rng = np.random.default_rng(cfg.seed)
    ids = sellers.seller_id.to_numpy()
    test_ids = set(rng.choice(ids, size=int(0.3 * len(ids)), replace=False))
    table = T.landmark_table(seen, events_seen, LANDMARKS, cutoff=cfg.score_week)
    train, test = table[~table.seller_id.isin(test_ids)], table[table.seller_id.isin(test_ids)]
    cph = T.fit(train)
    c_test = T.holdout_concordance(cph, test)
    test = test.assign(risk=T.risk_at_horizon(cph, test))
    test = test.assign(tier=T.tier(test.risk.to_numpy()))

    snap = T.snapshot(seen, cfg.score_week + 1)
    snap["risk_12w"] = T.risk_at_horizon(cph, snap)
    snap["tier"] = T.tier(snap.risk_12w.to_numpy())
    already = snap.seller_id.map(events_seen).notna()
    snap.loc[already, "tier"] = "In decline"
    snap["decline_week"] = snap.seller_id.map(events_seen)

    # 3. diagnose -----------------------------------------------------------
    diag = D.diagnose(seen, cfg.score_week)
    board = (
        snap.merge(diag, on="seller_id")
        .merge(sellers[["seller_id", "category", "tier", "true_cause"]].rename(columns={"tier": "seller_tier"}), on="seller_id")
    )
    flagged = board[board.tier.isin(["In decline", "High", "Watch"])].copy()

    acc_base = flagged[flagged.true_cause != "none"]
    accuracy = float((acc_base.primary_cause == acc_base.true_cause).mean())
    confusion = pd.crosstab(acc_base.true_cause, acc_base.primary_cause)
    false_flags = int((flagged.true_cause == "none").sum())

    # 4. prescribe ----------------------------------------------------------
    playbook = P.load_playbook()
    plan = P.prescribe(flagged, playbook)
    plan = plan.merge(flagged[["seller_id", "tier", "primary_cause", "category", "seller_tier"]], on="seller_id")

    # 5. follow up ----------------------------------------------------------
    eligible = flagged.loc[flagged.primary_cause != "unclear", "seller_id"].tolist()
    treated = E.assign(eligible, seed=ASSIGN_SEED)
    panel = apply_playbook(sellers, weekly, treated, cfg)
    sub = panel[panel.seller_id.isin(eligible)]
    res = E.did(sub, treated, cfg.treat_week, DID_WINDOW)
    es = E.event_study(sub, treated, cfg.treat_week, DID_WINDOW)
    truth = E.true_effect(weekly, panel, treated, cfg.treat_week, DID_WINDOW[1])

    # 6. outputs ------------------------------------------------------------
    sellers.round(4).to_csv(out / "data" / "sellers.csv", index=False)
    weekly.round(4).to_csv(out / "data" / "weekly_panel.csv", index=False)
    rep = out / "reports"
    cols = ["seller_id", "category", "seller_tier", "tier", "risk_12w", "decline_week", "primary_cause",
            "gmv_base_wk", "gmv_recent_wk", "traffic", "conversion", "basket"]
    board.sort_values("risk_12w", ascending=False)[cols].round(4).to_csv(rep / "triage_week40.csv", index=False)
    plan.to_csv(rep / "action_plan.csv", index=False)
    confusion.to_csv(rep / "diagnosis_confusion.csv")

    metrics = dict(
        sellers=len(sellers),
        flagged=len(flagged),
        flagged_by_tier=flagged.tier.value_counts().to_dict(),
        false_flags=false_flags,
        holdout_c_index=round(float(c_test), 3),
        diagnosis_accuracy=round(accuracy, 3),
        gmv_at_stake_4w_m=round(float(plan.gmv_at_stake_m.sum()), 1),
        recoverable_4w_m=round(float(plan.recoverable_m.sum()), 1),
        did_uplift=round(float(res["att_pct"]), 4),
        did_ci=[round(float(x), 4) for x in res["ci_pct"]],
        true_uplift=round(truth, 4),
        treated=len(treated),
        holdout=len(eligible) - len(treated),
    )

    if make_figures:
        V.setup()
        pulse = V.portfolio_pulse(seen, events_seen, cfg.score_week, fig_dir / "01_portfolio_pulse.png")
        metrics["pulse"] = pulse
        V.km_by_tier(test, fig_dir / "02_risk_tiers.png")
        V.hazard_ratios(cph, T.FEATURE_LABELS, fig_dir / "03_early_warning_signals.png")
        ex = (
            plan[(plan.primary_cause.isin(["stock_out", "price_gap", "campaign_dropoff"]))]
            .merge(flagged[["seller_id", "true_cause"]], on="seller_id")
        )
        ex = ex[ex.true_cause == ex.primary_cause].sort_values("gmv_at_stake_m", ascending=False).iloc[0]
        row = flagged.set_index("seller_id").loc[ex.seller_id]
        row["seller_id"] = ex.seller_id
        info = sellers.set_index("seller_id").loc[ex.seller_id]
        V.seller_waterfall(row, info, D.SIGNALS, fig_dir / "04_seller_diagnosis.png")
        V.cause_mix(flagged, plan, D.CAUSE_LABEL, fig_dir / "05_root_cause_mix.png")
        V.action_matrix(plan, flagged, playbook, D.CAUSE_LABEL, fig_dir / "06_action_matrix.png")
        V.did_figure(sub, treated, es, res, truth, cfg.treat_week, DID_WINDOW, fig_dir / "07_follow_up_uplift.png")
        V.banner(out / "assets" / "social_preview.png")
        V.banner(out / "assets" / "banner.png", size=(12.8, 4.6), title_y=0.6)
        metrics["example_seller"] = ex.seller_id

    (rep / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str))
    _demo_data(seen, board, flagged, plan, playbook, metrics, out / "demo" / "data.js", cfg)
    return metrics


def _demo_data(seen, board, flagged, plan, playbook, metrics, path: Path, cfg: SimConfig) -> None:
    """Compact JSON for the static demo page."""
    series = (
        seen[seen.seller_id.isin(flagged.seller_id)]
        .pivot(index="seller_id", columns="week", values="gmv_adj")
        .round(1)
    )
    p = plan.set_index("seller_id")
    recs = []
    for r in flagged.sort_values("risk_12w", ascending=False).itertuples():
        a = p.loc[r.seller_id]
        recs.append(
            dict(
                id=r.seller_id,
                cat=r.category,
                seg=r.seller_tier,
                tier=r.tier,
                risk=round(float(r.risk_12w), 3),
                dw=None if pd.isna(r.decline_week) else int(r.decline_week),
                base=round(float(r.gmv_base_wk), 1),
                now=round(float(r.gmv_recent_wk), 1),
                legs=dict(traffic=round(r.traffic, 4), conversion=round(r.conversion, 4), basket=round(r.basket, 4)),
                signals={s: round(float(getattr(r, f"c_{s}")), 4) for s in D.SIGNALS},
                cause=r.primary_cause,
                action=a.action,
                owner=a.owner,
                effort=int(a.effort),
                first_step=a.first_step,
                kpi=a.kpi,
                stake=float(a.gmv_at_stake_m),
                rec=float(a.recoverable_m),
                gmv=series.loc[r.seller_id].tolist(),
            )
        )
    payload = dict(
        meta=dict(score_week=cfg.score_week, sellers=metrics["sellers"], c_index=metrics["holdout_c_index"],
                  accuracy=metrics["diagnosis_accuracy"], uplift=metrics["did_uplift"], truth=metrics["true_uplift"]),
        causes=D.CAUSE_LABEL,
        sellers=recs,
    )
    path.parent.mkdir(exist_ok=True)
    path.write_text("// generated by seller_doctor.pipeline - synthetic data\nwindow.SD = " + json.dumps(payload, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    m = run()
    print(json.dumps({k: v for k, v in m.items() if k != "pulse"}, indent=2, default=str))
