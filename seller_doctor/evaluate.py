"""Follow-up: did the action work?

Flagged sellers are split at random into a treated group (playbook applied)
and a holdout. A two-way fixed-effects difference-in-differences on log GMV
(seller and week effects, errors clustered by seller) estimates the uplift.
An event-study version checks that the two groups moved together before launch.

In the simulation the true effect is known, so the estimate can be checked
against it. That validates the method; it is not a business result.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


def assign(ids: list[str], share: float = 0.5, seed: int = 11) -> set[str]:
    rng = np.random.default_rng(seed)
    ids = sorted(ids)
    k = int(round(len(ids) * share))
    return set(rng.choice(ids, size=k, replace=False))


def did(panel: pd.DataFrame, treated: set[str], launch: int, window: tuple[int, int]) -> dict:
    d = panel[panel.week.between(*window)].copy()
    d["treated"] = d.seller_id.isin(treated).astype(int)
    d["post"] = (d.week >= launch).astype(int)
    d["y"] = np.log1p(d["gmv"])
    m = smf.ols("y ~ treated:post + C(seller_id) + C(week)", data=d).fit(
        cov_type="cluster", cov_kwds={"groups": d["seller_id"].factorize()[0]}
    )
    b = m.params["treated:post"]
    lo, hi = m.conf_int().loc["treated:post"]
    return dict(att_log=b, att_pct=np.expm1(b), ci_pct=(np.expm1(lo), np.expm1(hi)), n=d.seller_id.nunique())


def event_study(panel: pd.DataFrame, treated: set[str], launch: int, window: tuple[int, int]) -> pd.DataFrame:
    d = panel[panel.week.between(*window)].copy()
    d["treated"] = d.seller_id.isin(treated).astype(int)
    d["rel"] = d.week - launch
    d["y"] = np.log1p(d["gmv"])
    rels = sorted(r for r in d.rel.unique() if r != -1)
    for r in rels:
        d[f"e{r + 100}"] = ((d.rel == r) & (d.treated == 1)).astype(int)
    terms = " + ".join(f"e{r + 100}" for r in rels)
    m = smf.ols(f"y ~ {terms} + C(seller_id) + C(week)", data=d).fit(
        cov_type="cluster", cov_kwds={"groups": d["seller_id"].factorize()[0]}
    )
    ci = m.conf_int()
    out = [dict(rel=-1, coef=0.0, lo=0.0, hi=0.0)]
    for r in rels:
        k = f"e{r + 100}"
        out.append(dict(rel=r, coef=m.params[k], lo=ci.loc[k, 0], hi=ci.loc[k, 1]))
    return pd.DataFrame(out).sort_values("rel").reset_index(drop=True)


def true_effect(original: pd.DataFrame, treated_panel: pd.DataFrame, treated: set[str], launch: int, end: int) -> float:
    """Average log uplift on treated sellers vs. their own untreated path (known only in simulation)."""
    m = original.seller_id.isin(treated) & original.week.between(launch, end)
    a = np.log1p(treated_panel.loc[m, "gmv"]).to_numpy()
    b = np.log1p(original.loc[m, "gmv"]).to_numpy()
    return float(np.expm1(np.mean(a - b)))
