import numpy as np
import pandas as pd
import pytest

from seller_doctor import diagnose as D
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


def test_playbook_covers_every_cause():
    pb = load_playbook()
    for c in list(D.CAUSE_LABEL):
        assert c in pb
        assert {"action", "owner", "effort", "expected_recovery", "kpi"} <= set(pb[c])


def test_prescription_is_ranked():
    pb = load_playbook()
    f = pd.DataFrame(dict(seller_id=["A", "B"], primary_cause=["price_gap", "slow_delivery"],
                          gmv_base_wk=[100.0, 100.0], gmv_recent_wk=[60.0, 60.0]))
    plan = prescribe(f, pb)
    assert plan.priority.is_monotonic_decreasing
    assert plan.loc[plan.seller_id == "A", "gmv_at_stake_m"].item() == pytest.approx(160.0)
