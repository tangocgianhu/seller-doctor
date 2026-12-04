<p align="center">
  <img src="assets/banner.png" alt="Seller Doctor: early warning, root-cause diagnosis and an owned action playbook for key strategic sellers" width="100%">
</p>

<p align="center">
  <a href="https://tangocgianhu.github.io/seller-doctor/demo/"><b>Live demo</b></a> ·
  <a href="docs/initiative_memo.md">One-page memo</a> ·
  <a href="docs/90_day_plan.md">90-day plan</a> ·
  <a href="docs/methodology.md">Methodology</a>
</p>

<p align="center">
  <img alt="CI" src="https://github.com/tangocgianhu/seller-doctor/actions/workflows/ci.yml/badge.svg">
  <img alt="Python" src="https://img.shields.io/badge/python-3.11%2B-1d2433">
  <img alt="Data" src="https://img.shields.io/badge/data-synthetic-8a919e">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-1d2433">
</p>

# Seller Doctor

A key-account team usually learns that a strategic seller is in trouble from the monthly GMV report, after the damage is done. By then the conversation with the seller is about what went wrong, not about what to do next week.

Seller Doctor is the working routine I would propose for a Key Strategic Seller team in its first 90 days: a weekly loop that **spots sellers who are starting to slip, explains why in operational terms, hands the fix to the team that owns it, and measures whether the fix worked.**

This repository is a concept demo. It runs end to end on a synthetic portfolio of 600 sellers so the whole loop can be inspected, criticised and re-run. None of the numbers below describe a real marketplace or a real seller.

> **Why now.** Marketplace competition in Vietnam has tightened: industry trackers put Shopee's share of e-commerce GMV at about 56% at the end of 2025, down from 64% a year earlier, while TikTok Shop rose from 29% to 41% (Metric.vn). Large Mall stores generate many times the GMV of a regular shop, so losing a handful of them to a competitor moves the total. Keeping strategic sellers healthy is a growth lever, not only a service task.

---

## The loop

| Step | Question | Method | Output |
|---|---|---|---|
| **1. Triage** | Who is about to slip? | Landmark Cox model on four-week changes vs. each seller's own baseline | 12-week decline risk; state: *In decline / High / Watch / Stable* |
| **2. Diagnose** | Why? | Exact split of GMV = traffic × conversion × basket, then within-seller elasticities of five operational signals | Primary root cause per seller |
| **3. Prescribe** | Who fixes it, and what first? | Playbook (`config/playbook.yaml`) mapping cause → action, owner team, effort, KPI | Ranked action list with GMV at stake |
| **4. Follow up** | Did it work? | Randomised holdout + difference-in-differences | Measured uplift with confidence interval |

```
weekly seller panel ─▶ triage ─▶ diagnose ─▶ prescribe ─▶ owner teams act ─▶ follow up
        ▲                                                                        │
        └──────────── measured uplift recalibrates the playbook ◀───────────────┘
```

## What the demo shows

### 1. Totals hide the sellers who are sliding

<img src="reports/figures/01_portfolio_pulse.png" alt="Portfolio GMV per week and cumulative count of sellers in sustained decline">

Portfolio GMV is down about 16% from baseline, which looks like a soft quarter. Underneath, 97 of 600 sellers have dropped below 70% of their own baseline for three weeks running. A portfolio view cannot tell those two stories apart; a seller-level view can.

### 2. The risk score separates sellers before GMV falls

<img src="reports/figures/02_risk_tiers.png" alt="Kaplan-Meier curves of held-out sellers by predicted risk tier">

On sellers held out from model fitting, the High tier declines far faster than Watch or Stable. Held-out concordance is **0.73**. That is useful, not magic: a shock that starts after the snapshot cannot be seen in it, which is why the board is refreshed every week.

<img src="reports/figures/03_early_warning_signals.png" alt="Hazard ratios of early warning signals">

Each signal is oriented so that "worse" points right. Every one carries independent information about decline risk, which is the argument for watching operational signals rather than GMV alone.

### 3. Every flagged seller gets a cause, not just a score

<img src="reports/figures/04_seller_diagnosis.png" alt="Driver waterfall and signal attribution for one seller">

For seller S0538 the left panel shows the loss is almost entirely traffic, and the right panel traces that traffic to the seller having stopped joining campaigns. That points to a specific team and a specific first step, which a GMV chart alone would not.

Because the simulation plants one cause per affected seller, the diagnosis can be scored: the primary cause matches the planted one for **157 of 159** flagged sellers that had one (`reports/diagnosis_confusion.csv`). Real data will be noisier, with mixed causes and causes outside the five signals, which is what the *No single driver* bucket and the "deep-dive call first" playbook entry are for.

### 4. The fixes sit with different teams, so the list has to be routed

<img src="reports/figures/05_root_cause_mix.png" alt="Flagged sellers and GMV at stake by root cause">

<img src="reports/figures/06_action_matrix.png" alt="Impact versus effort matrix of playbook actions">

Pricing and campaign actions recover the most GMV for the least coordination, so they go first. Stock-outs are worth as much but need fulfilment and the seller's own operations, so they are planned as a project. The recovery shares behind these bubbles are planning assumptions in `config/playbook.yaml`, to be replaced by measured uplift after the first cohort.

### 5. The follow-up measures uplift honestly

<img src="reports/figures/07_follow_up_uplift.png" alt="Difference-in-differences: playbook vs holdout">

Flagged sellers are split at random into a playbook group and a holdout. In the simulation the true effect is known (+35%); the two-way fixed-effects estimate is **+33% (95% CI +26% to +41%)** and the pre-launch coefficients are flat. This checks that the measurement method works; it is not evidence that any real intervention works. In practice the holdout would be small and time-boxed, agreed with the KAM team.

## The board a KAM would open on Monday

<a href="https://tangocgianhu.github.io/seller-doctor/demo/"><img src="assets/demo_screenshot.png" alt="Seller Doctor triage board"></a>

The [live demo](https://tangocgianhu.github.io/seller-doctor/demo/) is a static page built from the pipeline output: filter by state, category or cause, click a seller, and read the diagnosis and the prescription with its owner, effort, first step and success KPI.

## Run it

```bash
git clone https://github.com/tangocgianhu/seller-doctor.git
cd seller-doctor
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make all        # simulate, model, write reports/ and demo/data.js
make test       # unit tests
make demo       # serve the board at http://localhost:8000/demo/
```

Runs in under ten seconds on a laptop.

## Repository map

```
seller_doctor/
  simulate.py     synthetic weekly seller panel with planted root causes
  triage.py       seasonal adjustment, decline definition, landmark Cox model
  diagnose.py     driver tree split and within-seller signal attribution
  prescribe.py    playbook lookup, GMV at stake, priority
  evaluate.py     randomised holdout, DiD and event study
  viz.py          chart style and figure builders
  pipeline.py     runs the loop and writes every output
config/playbook.yaml     cause -> action, owner, effort, KPI
reports/                 figures, triage board, action plan, metrics.json
demo/                    static triage board (GitHub Pages)
docs/                    memo, 90-day plan, methodology, market audit template
tests/                   unit tests
```

## What changes with real data

- **Inputs.** Seller-week tables the team already has: sessions, orders, GMV, top-SKU stock, price vs. the cheapest comparable listing, campaign enrolment, delivery days, rating. A competitor price feed and a monthly manual audit of competing stores (template in `docs/market_audit_template.csv`) cover the outside view.
- **Thresholds.** The 70%-for-three-weeks decline rule and the risk cut-offs are starting points to agree with the team, not fixed choices.
- **Causes.** Five signals will not explain everything. Brand-side supply, a competitor launch or the seller's own-site promotions show up as *No single driver* and go to a KAM call before any action.
- **Learning.** After each cohort, measured uplift per action replaces the planning recovery shares, and the impact × effort ranking updates itself.

## Limitations

The data is simulated, so the model fit and the diagnosis accuracy are upper bounds; they show the pipeline is wired correctly, not how well it will do on real sellers. The causal claim in step 4 rests on random assignment; without it, the estimate is only as good as the parallel-trends assumption. Nineteen of the 178 flagged sellers had no planted problem, a false-alarm cost the team would need to agree is acceptable.

---

Built by **Ta Ngoc Gia Nhu** as an initiative proposal for a Key Strategic Seller / Business Development role. MSc Data Science candidate (VNU-HUS), four years in B2B business development. [LinkedIn](https://www.linkedin.com/in/tangocgianhu/)
