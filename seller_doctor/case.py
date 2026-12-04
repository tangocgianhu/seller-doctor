"""Simulated case data: one seller followed from the Monday flag to the results review.

Everything here is read from the same synthetic run as the rest of the repo:
the week-40 board, the plan and brief, the post-launch panel (treated sellers
get part of their shock reversed from week 42) and the holdout. The case page
(demo/case.html) only renders what this module writes to demo/case_data.js.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import diagnose as D
from . import evaluate as E
from . import triage as T

LAUNCH = 42
REVIEW_END = 49           # results review after eight weeks of data (weeks 42-49)
RAMP_WEEKS = 4            # planned GMV path reaches the target in four weeks
MID_CHECK = 43            # week 3 of the 30-day plan (week 1 = agree, week 2 = launch)


def _adjusted(panel: pd.DataFrame, weekly: pd.DataFrame, sellers: pd.DataFrame) -> pd.DataFrame:
    """Seasonally adjust a (possibly treated) panel with the index of the untreated panel."""
    w = panel.merge(sellers[["seller_id", "category"]], on="seller_id")
    idx = T.seasonal_index(weekly, sellers, "gmv")
    w = w.merge(idx, on=["category", "week"])
    w["gmv_adj"] = w["gmv"] / w["idx_gmv"]
    base = w[w.week.between(*T.BASELINE)].groupby("seller_id")["gmv_adj"].mean().rename("gmv_base")
    w = w.merge(base, on="seller_id")
    w["ratio"] = w["gmv_adj"] / w["gmv_base"]
    return w.sort_values(["seller_id", "week"])


def _r(x, n=1):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def build_case(case_id, panel, weekly, sellers, board, flagged, plan, briefs, growth, treated, eligible,
               metrics, playbook, cfg) -> dict:
    adj = _adjusted(panel, weekly, sellers)
    by = {sid: g.set_index("week") for sid, g in adj[adj.week <= REVIEW_END].groupby("seller_id")}
    b = briefs[case_id]
    cause = b["cause"]
    sig = {"campaign_dropoff": "campaign_rate", "price_gap": "price_gap", "stock_out": "oos_rate",
           "slow_delivery": "ship_days", "rating_decline": "rating"}[cause]
    me = by[case_id]
    row = flagged.set_index("seller_id").loc[case_id]

    # ---- 1. Monday report ---------------------------------------------------
    pl = plan.copy()
    top = pl[pl.primary_cause != "unclear"].head(10)
    owners = (pl[pl.primary_cause != "unclear"].groupby("owner")
              .agg(plans=("seller_id", "size"), rec=("recoverable_m", "sum"), effort=("effort", "mean"))
              .sort_values("rec", ascending=False).reset_index())
    ev = flagged.decline_week.dropna()
    weekly_report = dict(
        flagged=int(len(flagged)),
        by_tier={k: int(v) for k, v in flagged.tier.value_counts().items()},
        new_decline=int(ev.between(cfg.score_week - 3, cfg.score_week).sum()),
        stake=_r(plan.gmv_at_stake_m.sum()),
        rec=_r(plan.recoverable_m.sum()),
        quick=int(metrics["quick_wins"]),
        unclear=int((pl.primary_cause == "unclear").sum()),
        gmv_change=_r(metrics.get("pulse", {}).get("gmv_change", np.nan), 4),
        eligible=len(eligible), treated=len(treated),
        top=[dict(id=r.seller_id, cat=r.category, seg=r.seller_tier, tier=r.tier, cause=r.primary_cause,
                  action=r.action, owner=r.owner, effort=int(r.effort), rec=_r(r.recoverable_m),
                  group="Act now" if r.seller_id in treated else "Holdout") for r in top.itertuples()],
        owners=[dict(owner=r.owner, plans=int(r.plans), rec=_r(r.rec), effort=_r(r.effort)) for r in owners.itertuples()],
        causes={k: int(v) for k, v in pl.primary_cause.value_counts().items()},
    )

    # ---- 2. internal alignment ---------------------------------------------
    same = pl[pl.primary_cause == cause]
    owner = same.owner.iloc[0]
    sw = weekly[weekly.week.between(*T.BASELINE)].groupby("seller_id")[sig].mean()
    sn = weekly[weekly.week.between(cfg.score_week - 3, cfg.score_week)].groupby("seller_id")[sig].mean()
    align = dict(
        owner=owner, n=int(len(same)),
        n_act=int(same.seller_id.isin(treated).sum()), n_hold=int((~same.seller_id.isin(treated)).sum()),
        options={k: int(v) for k, v in same[same.seller_id.isin(treated)].action.value_counts().items()},
        rec_act=_r(same[same.seller_id.isin(treated)].recoverable_m.sum()),
        bridge=dict(name=next((x for x in same.bridge.fillna("") if x), ""),
                    n=int((same[same.seller_id.isin(treated)].bridge.fillna("") != "").sum())),
        sellers=[dict(id=r.seller_id, seg=r.seller_tier, cat=r.category, action=r.action, rec=_r(r.recoverable_m),
                      base=_r(sw[r.seller_id], 3), now=_r(sn[r.seller_id], 3))
                 for r in same[same.seller_id.isin(treated)].itertuples()],
    )

    # ---- 3. seller business review -----------------------------------------
    raw = weekly[weekly.seller_id == case_id].set_index("week")
    peers = board[(board.category == row.category) & (board.seller_tier == row.seller_tier)]
    peer_ids = peers.seller_id.tolist()
    pn = sn.reindex(peer_ids)
    peer_ratio = peers.gmv_recent_wk / peers.gmv_base_wk
    review = dict(
        gmv=[_r(me.loc[w, "gmv_adj"]) for w in range(1, cfg.score_week + 1)],
        signal=[_r(raw.loc[w, sig], 3) for w in range(1, cfg.score_week + 1)],
        sig=sig,
        peers=dict(n=len(peer_ids), sig_median=_r(pn.median(), 3), sig_p75=_r(pn.quantile(.75), 3),
                   gmv_change_median=_r(peer_ratio.median() - 1, 4)),
    )

    # ---- 4. execution tracker ----------------------------------------------
    now, target = b["now_wk"], b["target_wk"]
    weeks = list(range(cfg.score_week + 1, REVIEW_END + 1))
    pw = weekly.set_index(["seller_id", "week"])
    pp = panel.set_index(["seller_id", "week"])
    track = []
    for w in weeks:
        planned = now if w < LAUNCH else now + (target - now) * min((w - LAUNCH + 1) / RAMP_WEEKS, 1)
        actual = float(me.loc[w, "gmv_adj"])
        r = actual / planned
        status = "On track" if r >= 0.95 else ("Watch" if r >= 0.85 else "Behind")
        track.append(dict(week=w, planned=_r(planned), actual=_r(actual), status=status if w >= LAUNCH else "Prep",
                          signal=_r(pp.loc[(case_id, w), sig], 3)))
    mid = next(t for t in track if t["week"] == MID_CHECK)
    start = float(sn[case_id])  # same 4-week average the brief shows as "now"
    goal = 0.7 if sig == "campaign_rate" else float(me.loc[T.BASELINE[0]:T.BASELINE[1]].get(sig, pd.Series([start])).mean())
    progress = (mid["signal"] - start) / (goal - start) if goal != start else 1.0
    gmv_ok = mid["actual"] >= 0.95 * mid["planned"]
    if gmv_ok and progress >= 0.5:
        decision = "Continue"
    elif progress >= 0.5:
        decision = "Continue, add support"
    else:
        decision = "Switch to the fallback option"

    # comparison seller: same cause and option, held out
    hold = same[~same.seller_id.isin(treated)]
    hold_same = hold[hold.option_id == pl.set_index("seller_id").loc[case_id, "option_id"]]
    comp_id = (hold_same if len(hold_same) else hold).iloc[0].seller_id
    comp = by[comp_id]
    tracker = dict(
        weeks=weeks, rows=track, launch=LAUNCH, mid=MID_CHECK, mid_decision=decision, mid_progress=_r(progress, 3), mid_goal=_r(goal, 3),
        mid_start=_r(start, 3), mid_gmv_ok=bool(gmv_ok),
        target=target, now=now, base=b["base_wk"],
        comp=dict(id=comp_id, seg=pl.set_index("seller_id").loc[comp_id, "seller_tier"],
                  cat=pl.set_index("seller_id").loc[comp_id, "category"],
                  ratio=[_r(comp.loc[w, "ratio"], 4) for w in range(cfg.score_week - 8, REVIEW_END + 1)],
                  sig=[_r(pw.loc[(comp_id, w), sig], 3) for w in range(cfg.score_week - 8, REVIEW_END + 1)]),
        me_ratio=[_r(me.loc[w, "ratio"], 4) for w in range(cfg.score_week - 8, REVIEW_END + 1)],
        me_sig=[_r(pp.loc[(case_id, w), sig], 3) for w in range(cfg.score_week - 8, REVIEW_END + 1)],
        ratio_weeks=list(range(cfg.score_week - 8, REVIEW_END + 1)),
    )

    # ---- 5. results review --------------------------------------------------
    sub = panel[panel.seller_id.isin(eligible)]
    res = E.did(sub, treated, LAUNCH, (32, REVIEW_END))
    cohort = adj[adj.seller_id.isin(eligible) & adj.week.between(32, REVIEW_END)].copy()
    cohort["grp"] = np.where(cohort.seller_id.isin(treated), "act", "hold")
    path = cohort.groupby(["grp", "week"]).ratio.median().unstack(0)
    post = sub[sub.week.between(LAUNCH, REVIEW_END) & sub.seller_id.isin(treated)]
    att = float(res["att_pct"])
    incr = float(post.gmv.sum() * att / (1 + att))

    per_cause = []
    pf = pl.set_index("seller_id")
    for c in [k for k in D.CAUSE_LABEL if k != "unclear"]:
        ids = [s for s in eligible if pf.loc[s, "primary_cause"] == c]
        t = set(ids) & treated
        if len(t) < 3 or len(set(ids) - t) < 3:
            continue
        rc = E.did(sub[sub.seller_id.isin(ids)], t, LAUNCH, (32, REVIEW_END))
        tp = pf.loc[list(t)]
        planned = float(tp.recoverable_m.sum() / (4 * tp.merge(flagged.set_index("seller_id")[["gmv_recent_wk"]],
                                                                 left_index=True, right_index=True).gmv_recent_wk.sum()))
        lo, hi = rc["ci_pct"]
        if lo <= 0:
            verdict = "Not yet clear: keep the planning share and pool with the next cohort"
        elif rc["att_pct"] >= 0.8 * planned:
            verdict = "Confirmed: keep the option and its planning share"
        else:
            verdict = "Below plan: lower the planning share to the measured level"
        per_cause.append(dict(cause=c, n_act=len(t), n_hold=len(ids) - len(t), planned=_r(planned, 4),
                              measured=_r(rc["att_pct"], 4), lo=_r(lo, 4), hi=_r(hi, 4), verdict=verdict))

    me_post = float(me.loc[REVIEW_END - 3:REVIEW_END, "gmv_adj"].mean())
    results = dict(
        att=_r(att, 4), lo=_r(res["ci_pct"][0], 4), hi=_r(res["ci_pct"][1], 4), n=int(res["n"]),
        incr=_r(incr), path_weeks=[int(w) for w in path.index],
        act=[_r(v, 4) for v in path["act"]], hold=[_r(v, 4) for v in path["hold"]],
        per_cause=per_cause,
        me_post=_r(me_post), me_now=now, me_base=b["base_wk"], me_target=target,
        comp_post=_r(comp.loc[REVIEW_END - 3:REVIEW_END, "gmv_adj"].mean()),
        comp_now=_r(comp.loc[cfg.score_week - 3:cfg.score_week, "gmv_adj"].mean()),
    )

    # ---- growth example ------------------------------------------------------
    g = growth[growth.effort <= 2].iloc[0] if (growth.effort <= 2).any() else growth.iloc[0]
    grow = dict(id=g.seller_id, cat=g.category, seg=g.seller_tier, now=_r(g.gmv_now_wk), up=_r(g.upside_4w_m),
                up_pct=_r(g.upside_pct, 4), lever=g.top_lever, play=g.play, owner=g.owner, effort=int(g.effort),
                seller_commits=g.seller_commits, platform_provides=g.platform_provides, first_step=g.first_step,
                kpi=g.kpi, levers={k: {kk: _r(vv, 4) for kk, vv in v.items()} for k, v in g.levers.items()})

    return dict(
        id=case_id, week=cfg.score_week, launch=LAUNCH, review_end=REVIEW_END, brief=b,
        cause_labels=D.CAUSE_LABEL, weekly_report=weekly_report, align=align, review=review,
        tracker=tracker, results=results, grow=grow,
    )


def write(case: dict, path: Path) -> None:
    path.write_text("// generated by seller_doctor.case - synthetic data\nwindow.CASE = "
                    + json.dumps(case, separators=(",", ":"), default=str) + ";\n")
