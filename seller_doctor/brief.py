"""Seller action briefs: a one-page plan a KAM can take into the seller meeting.

Each brief states the ask in one line, the evidence, the recommended option
with what the seller commits and what the platform provides, a 30-day
timeline with a mid-point switch rule, weekly KPIs and the options that were
considered. The same dictionary feeds the markdown file and the demo page.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .diagnose import CAUSE_LABEL
from .prescribe import CAUSE_SIGNAL

SIGNAL_LABEL = {
    "price_gap": "Price vs. cheapest comparable listing",
    "oos_rate": "Top SKUs out of stock",
    "campaign_rate": "Campaigns joined",
    "ship_days": "Median delivery time",
    "rating": "Shop rating",
}


def fmt_level(sig: str, v: float) -> str:
    if sig == "price_gap":
        return f"{v * 100:+.1f}%"
    if sig in ("oos_rate", "campaign_rate"):
        return f"{v * 100:.0f}%"
    if sig == "ship_days":
        return f"{v:.1f} days"
    return f"{v:.2f}★"


def _pct(x: float) -> str:
    return f"{x * 100:+.0f}%"


def _vnd(m: float) -> str:
    return f"VND {m / 1000:.2f}bn" if abs(m) >= 1000 else f"VND {m:,.0f}m"


def brief_data(row, plan_row, week: int, state_label: str) -> dict:
    """Everything a brief needs, as plain JSON-serialisable values."""
    cause = plan_row["primary_cause"] if "primary_cause" in plan_row else row.primary_cause
    legs = {k: float(np.expm1(getattr(row, k))) for k in ("traffic", "conversion", "basket")}
    evidence = None
    if cause in CAUSE_SIGNAL:
        sig, _ = CAUSE_SIGNAL[cause]
        evidence = dict(signal=sig, label=SIGNAL_LABEL[sig],
                        base=fmt_level(sig, getattr(row, f"base_{sig}")),
                        now=fmt_level(sig, getattr(row, f"now_{sig}")))
    secondary = None
    sc = plan_row.get("secondary_cause", "")
    if sc:
        s2, _ = CAUSE_SIGNAL[sc]
        secondary = dict(cause=sc, label=CAUSE_LABEL[sc], signal=SIGNAL_LABEL[s2],
                         base=fmt_level(s2, getattr(row, f"base_{s2}")),
                         now=fmt_level(s2, getattr(row, f"now_{s2}")))
    base, now = float(row.gmv_base_wk), float(row.gmv_recent_wk)
    rec_share = plan_row["recoverable_m"] / plan_row["gmv_at_stake_m"] if plan_row["gmv_at_stake_m"] else 0.0
    target = now + (base - now) * rec_share
    fallback = next((a for a in plan_row["alternatives"] if a["fits"]), None) or (
        plan_row["alternatives"][0] if plan_row["alternatives"] else None)
    return dict(
        id=row.seller_id,
        category=row.category,
        segment=row.seller_tier,
        state=state_label,
        week=week,
        cause=cause,
        cause_label=CAUSE_LABEL[cause],
        base_wk=round(base, 1),
        now_wk=round(now, 1),
        target_wk=round(target, 1),
        change=round(now / base - 1, 4) if base else 0.0,
        legs={k: round(v, 4) for k, v in legs.items()},
        evidence=evidence,
        secondary=secondary,
        action=plan_row["action"],
        why=plan_row["why"],
        owner=plan_row["owner"],
        effort=int(plan_row["effort"]),
        seller_commits=plan_row["seller_commits"],
        platform_provides=plan_row["platform_provides"],
        first_step=plan_row["first_step"],
        kpi=plan_row["kpi"],
        bridge=plan_row["bridge"],
        bridge_step=plan_row["bridge_step"],
        stake=float(plan_row["gmv_at_stake_m"]),
        rec=float(plan_row["recoverable_m"]),
        alternatives=plan_row["alternatives"],
        fallback=fallback["name"] if fallback else "",
    )


def to_markdown(b: dict) -> str:
    leg_name = {"traffic": "Traffic", "conversion": "Conversion", "basket": "Basket size"}
    main_leg = min(b["legs"], key=b["legs"].get)
    L = []
    L.append(f"# Action brief · {b['id']}")
    L.append("")
    L.append(f"{b['category']} · {b['segment']} · {b['state']} · prepared week {b['week']}")
    L.append("")
    if b["cause"] == "unclear":
        L.append(f"> **The ask:** a 30-minute call this week to find out why GMV is {_pct(b['change'])} "
                 f"against the seller's own baseline before we spend anything.")
    else:
        L.append(f"> **The ask:** agree on this plan, *{b['action']}*, to win back about "
                 f"{_vnd(b['rec'])} of the {_vnd(b['stake'])} lost every four weeks.")
    L.append("")
    L.append("## Situation")
    L.append("")
    L.append(f"- **GMV** {_vnd(b['now_wk'])} a week against a baseline of {_vnd(b['base_wk'])} "
             f"({_pct(b['change'])}), seasonally adjusted. That is {_vnd(b['stake'])} per four weeks.")
    L.append("- **Where it went** " + ", ".join(f"{leg_name[k]} {_pct(v)}" for k, v in b["legs"].items())
             + f". The loss sits mainly in {leg_name[main_leg].lower()}.")
    if b["evidence"]:
        e = b["evidence"]
        L.append(f"- **Why** {e['label']} moved from {e['base']} to {e['now']}: {b['cause_label'].lower()}.")
    else:
        L.append("- **Why** None of the five operational signals explains the drop on its own.")
    if b["secondary"]:
        s = b["secondary"]
        L.append(f"- **Also watch** {s['signal']} moved from {s['base']} to {s['now']} ({s['label'].lower()}).")
    L.append("")
    L.append(f"## Recommended plan: {b['action']}")
    L.append("")
    L.append(f"*Why this option:* {b['why']}")
    L.append("")
    L.append("| | |")
    L.append("|---|---|")
    L.append(f"| Seller commits | {b['seller_commits']} |")
    L.append(f"| Platform provides | {b['platform_provides']} |")
    L.append(f"| Owner team | {b['owner']} |")
    L.append(f"| Effort | {b['effort']} of 5 |")
    if b["cause"] != "unclear":
        L.append(f"| Planned recovery | {_vnd(b['rec'])} per 4 weeks; weekly GMV back to about {_vnd(b['target_wk'])} |")
    if b["bridge"]:
        L.append(f"| This week, while the plan lands | {b['bridge']}. {b['bridge_step']} |")
    L.append("")
    L.append("## 30-day timeline")
    L.append("")
    L.append("| Week | What happens | Who |")
    L.append("|---|---|---|")
    L.append(f"| 1 | {b['first_step']} Agree the plan and the KPI targets with the seller. | KAM, {b['owner']} |")
    L.append(f"| 2 | Launch. Seller: {b['seller_commits']} Platform: {b['platform_provides']} | Seller, {b['owner']} |")
    switch = f" If it is not moving, switch to: {b['fallback']}." if b["fallback"] else ""
    L.append(f"| 3 | Mid-point check on the KPI.{switch} | KAM |")
    L.append("| 4 | Review GMV against baseline and against holdout sellers; continue, scale or stop. | KAM, team lead |")
    L.append("")
    L.append("## Weekly KPIs")
    L.append("")
    L.append(f"- {b['kpi']}")
    if b["cause"] != "unclear":
        L.append(f"- Weekly GMV from {_vnd(b['now_wk'])} towards {_vnd(b['target_wk'])}")
        L.append(f"- {leg_name[main_leg]} back towards baseline (now {_pct(b['legs'][main_leg])})")
    L.append("")
    if b["alternatives"]:
        L.append("## Options considered")
        L.append("")
        L.append("| Option | Effort | Planned recovery | Fits this seller? |")
        L.append("|---|---|---|---|")
        for a in b["alternatives"]:
            fit = "Yes" if a["fits"] else "No"
            L.append(f"| {a['name']} | {a['effort']} of 5 | {_vnd(a['recoverable_m'])} | {fit}. {a['why']} |")
        L.append("")
    L.append("---")
    L.append("*Generated by seller_doctor from synthetic data. Recovery shares are planning assumptions "
             "in `config/playbook.yaml`, to be replaced by measured uplift.*")
    return "\n".join(L) + "\n"


def write_briefs(briefs: list[dict], folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.md"):
        old.unlink()
    idx = ["# Seller action briefs", "",
           "One-page plans for the highest-priority flagged sellers this week, ranked by recoverable GMV per unit of effort. "
           "Synthetic data.", "",
           "| Seller | State | Root cause | Recommended plan | Planned recovery / 4 wks |", "|---|---|---|---|---|"]
    for b in briefs:
        (folder / f"{b['id']}.md").write_text(to_markdown(b), encoding="utf-8")
        idx.append(f"| [{b['id']}]({b['id']}.md) | {b['state']} | {b['cause_label']} | {b['action']} | {_vnd(b['rec'])} |")
    (folder / "README.md").write_text("\n".join(idx) + "\n", encoding="utf-8")
