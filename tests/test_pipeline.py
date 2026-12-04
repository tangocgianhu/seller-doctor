import numpy as np
import pandas as pd
import pytest

from types import SimpleNamespace

from seller_doctor import brief as B
from seller_doctor import diagnose as D
from seller_doctor import growth as G
from seller_doctor import triage as T
from seller_doctor.prescribe import load_playbook, prescribe
from seller_doctor.simulate import ROOT_CAUSES, SimConfig, simulate


@pytest.fixture(scope="module")
def small():
    cfg = SimConfig(n_sellers=150, seed=3)
    sellers, weekly = simulate(cfg)
    adj = T.add_adjusted(weekly, sellers)
    return cfg, sellers, weekly, adj


def test_panel_shape_and_ranges(small):
    cfg, sellers, weekly, _ = small
    assert len(weekly) == cfg.n_sellers * cfg.n_weeks
    assert (weekly.gmv >= 0).all()
    assert weekly.oos_rate.between(0, 0.9).all()
    assert set(sellers.true_cause) <= set(ROOT_CAUSES) | {"none"}


def test_driver_split_is_exact(small):
    _, _, _, adj = small
    tree = D.decompose(adj, (37, 40))
    implied = np.log(tree.gmv_recent_wk / tree.gmv_base_wk)
    assert np.allclose(tree.total, implied, atol=1e-6)


def test_decline_only_after_baseline(small):
    _, _, _, adj = small
    ev = T.decline_week(adj).dropna()
    assert (ev > T.BASELINE[1]).all()


def test_landmark_table_has_no_leakage(small):
    _, _, _, adj = small
    seen = adj[adj.week <= 40]
    ev = T.decline_week(seen)
    tab = T.landmark_table(seen, ev, [20, 28, 36], cutoff=40)
    assert (tab.landmark + tab.duration <= 40 + 1e-9).all()
    assert (tab.duration > 0).all()


def test_unshocked_sellers_rarely_get_a_cause(small):
    _, sellers, _, adj = small
    dg = D.diagnose(adj, 40).merge(sellers[["seller_id", "true_cause"]], on="seller_id")
    clean = dg[dg.true_cause == "none"]
    assert (clean.primary_cause == "unclear").mean() > 0.7


OPTION_KEYS = {"id", "name", "why", "effort", "expected_recovery", "seller_commits",
               "platform_provides", "first_step"}


def test_playbook_covers_every_cause():
    pb = load_playbook()
    for c in list(D.CAUSE_LABEL):
        assert c in pb
        assert {"label", "owner", "kpi", "options"} <= set(pb[c])
        for o in pb[c]["options"]:
            assert OPTION_KEYS <= set(o), (c, o.get("id"))
        main = [o for o in pb[c]["options"] if o.get("role") != "bridge"]
        assert not main[-1].get("when"), f"{c}: last option must be the unconditional default"


def _seller(seller_id, segment, gap_now, base_gmv=300.0, now_gmv=180.0, cause="price_gap"):
    levels = dict(price_gap=(0.0, gap_now), oos_rate=(0.04, 0.05), campaign_rate=(0.6, 0.6),
                  ship_days=(2.5, 2.6), rating=(4.7, 4.7))
    row = dict(seller_id=seller_id, category="Electronics", seller_tier=segment, tier="In decline",
               primary_cause=cause, secondary_cause="", gmv_base_wk=base_gmv, gmv_recent_wk=now_gmv,
               traffic=-0.05, conversion=np.log(now_gmv / base_gmv) + 0.05, basket=0.0)
    for sig, (b, n) in levels.items():
        row[f"base_{sig}"], row[f"now_{sig}"] = b, n
    return row


def test_prescription_is_ranked():
    pb = load_playbook()
    f = pd.DataFrame(dict(seller_id=["A", "B"], primary_cause=["price_gap", "slow_delivery"],
                          gmv_base_wk=[100.0, 100.0], gmv_recent_wk=[60.0, 60.0]))
    plan = prescribe(f, pb)
    assert plan.priority.is_monotonic_decreasing
    assert plan.loc[plan.seller_id == "A", "gmv_at_stake_m"].item() == pytest.approx(160.0)


def test_option_depends_on_segment_and_severity():
    pb = load_playbook()
    f = pd.DataFrame([_seller("MALL", "Mall Official", 0.12), _seller("PREF", "Preferred+", 0.12),
                      _seller("SMALL", "Preferred+", 0.03)])
    plan = prescribe(f, pb).set_index("seller_id")
    assert plan.loc["MALL", "option_id"] == "exclusive_bundle"
    assert plan.loc["PREF", "option_id"] == "structured_repricing"
    assert plan.loc["SMALL", "option_id"] == "co_funded_voucher"
    for alts in plan.alternatives:
        assert alts and all({"id", "fits", "recoverable_m"} <= set(a) for a in alts)


def test_brief_has_every_section():
    pb = load_playbook()
    row = _seller("S1", "Mall Official", 0.12)
    pr = prescribe(pd.DataFrame([row]), pb).iloc[0].to_dict()
    b = B.brief_data(SimpleNamespace(**row), pr, 40, "In decline since week 33")
    md = B.to_markdown(b)
    for h in ("# Action brief · S1", "The ask", "## Situation", "## Recommended plan",
              "## 30-day timeline", "## Weekly KPIs", "## Options considered"):
        assert h in md, h
    assert b["now_wk"] <= b["target_wk"] <= b["base_wk"]


def test_growth_only_for_stable_sellers():
    rng = np.random.default_rng(0)
    rows = []
    for i in range(40):
        r = _seller(f"G{i}", "Mall Official" if i % 2 else "Preferred+", rng.normal(0, 0.05))
        r.update(tier="Stable" if i < 30 else "High", gmv_recent_wk=float(rng.uniform(100, 400)),
                 now_oos_rate=float(rng.uniform(0, .15)), now_campaign_rate=float(rng.uniform(.2, .9)),
                 now_ship_days=float(rng.uniform(1.5, 4)), now_rating=float(rng.uniform(4.3, 4.9)))
        rows.append(r)
    board = pd.DataFrame(rows)
    el = pd.Series(dict(price_gap=-1.5, oos_rate=-1.0, campaign_rate=0.4, ship_days=-0.08, rating=0.5))
    g = G.headroom(board, el, G.load_plays())
    assert len(g) == 30 and set(g.seller_id) <= set(board[board.tier == "Stable"].seller_id)
    assert (g.upside_4w_m >= 0).all()
    assert g.top_lever.isin(list(G.DIRECTION)).all()
    assert (g.upside_pct <= np.expm1(G.CLOSURE * G.MAX_GAIN) + 1e-9).all()


def test_brand_day_and_traffic_boost_conditions():
    pb = load_playbook()
    big = _seller("BIG", "Mall Flagship", 0.0, base_gmv=300.0, cause="campaign_dropoff")
    big.update(base_campaign_rate=0.8, now_campaign_rate=0.1, traffic=-0.6, conversion=0.0)
    oos = dict(big, seller_id="OOS", now_oos_rate=0.15)
    small = dict(big, seller_id="SMALL", gmv_base_wk=120.0, gmv_recent_wk=70.0)
    conv = dict(big, seller_id="CONV", traffic=-0.05, conversion=-0.5)
    plan = prescribe(pd.DataFrame([big, oos, small, conv]), pb).set_index("seller_id")
    assert plan.loc["BIG", "option_id"] == "brand_day"
    assert plan.loc["OOS", "option_id"] != "brand_day"      # no brand day without stock
    assert plan.loc["SMALL", "option_id"] != "brand_day"
    assert plan.loc["BIG", "bridge"].startswith("Co-funded ads")
    assert plan.loc["CONV", "bridge"] == ""                # paid traffic only when the leak is traffic
