<p align="center">
  <img src="assets/banner_orange.png" alt="Seller Doctor: early warning, root-cause diagnosis and an owned action playbook for key strategic sellers" width="100%">
</p>

<p align="center">
  <a href="https://tangocgianhu.github.io/seller-doctor/demo/"><b>Live demo</b></a> ·
  <a href="https://tangocgianhu.github.io/seller-doctor/demo/case.html"><b>Simulated case</b></a> ·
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

Seller Doctor is the working routine I would propose for a Key Strategic Seller team in its first 90 days: a weekly loop that **spots sellers who are starting to slip, explains why in operational terms, turns the cause into a plan the seller and the owning team both sign up to, and measures whether it worked.** For sellers who are healthy, the same data points to the next growth play.

This repository is a concept demo. It runs end to end on a synthetic portfolio of 600 sellers so the whole loop can be inspected, criticised and re-run. None of the numbers below describe a real marketplace or a real seller.

> **Why now.** Marketplace competition in Vietnam has tightened: industry trackers put Shopee's share of e-commerce GMV at about 56% at the end of 2025, down from 64% a year earlier, while TikTok Shop rose from 29% to 41% (Metric.vn). Large Mall stores generate many times the GMV of a regular shop, so losing a handful of them to a competitor moves the total. Keeping strategic sellers healthy is a growth lever, not only a service task.

---

## The loop

| Step | Question | Method | Output |
|---|---|---|---|
| **1. Triage** | Who is about to slip? | Landmark Cox model on four-week changes vs. each seller's own baseline | 12-week decline risk; state: *In decline / High / Watch / Stable* |
| **2. Diagnose** | Why? | Exact split of GMV = traffic × conversion × basket, then within-seller elasticities of five operational signals | Primary root cause per seller |
| **3. Prescribe** | What do we do, and who does it? | Solution library (`config/playbook.yaml`): 2-3 options per cause, each with conditions, what the seller commits and what the platform provides | Chosen option per seller, alternatives, a one-page action brief |
| **3b. Grow** | Where can healthy sellers grow? | Peer benchmark: each lever vs. the top quartile of the same category × segment, sized with the fitted elasticities | One growth play per stable seller with planned upside |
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

Campaign and stock-out fixes need the least coordination, so they are the quick wins. Price gaps are worth the most: about VND 3.1bn of the VND 9.8bn planned recovery per four weeks. Across the 178 flagged sellers, 49 have a plan with effort 2 or lower. The recovery shares behind these bubbles are planning assumptions in `config/playbook.yaml`, to be replaced by measured uplift after the first cohort.

### 5. From a cause to a plan the seller signs up to

A cause is not yet a plan. The solution library holds two or three options per cause, and the choice depends on the seller. A Mall store with a wide price gap is offered an exclusive bundle; a Preferred+ store with the same gap gets a structured repricing; a small gap gets a co-funded voucher. Every option says what the seller commits, what the platform provides, the first step and the KPI. The largest flagship brands with stock in place are offered a Brand Day: a dedicated day with a livestream marathon, homepage placement and platform vouchers on top of brand-funded ones. Where a quick action can run in parallel it is added as a bridge: a competitor price watch, redirecting traffic to in-stock SKUs, or co-funded ads credit when the loss is in traffic and shoppers who arrive still buy.

Extra exposure is always bought through labelled ads, placements and campaign slots. Search and recommendation ranking belong to the teams that tune them for shoppers; quietly ranking one partner higher would trade relevance and fairness to other sellers for one account's numbers.

For each of the top sellers the pipeline writes a one-page **action brief** (`reports/briefs/`, for example [S0538](reports/briefs/S0538.md)): the ask, the situation in numbers, the recommended plan, a 30-day timeline with a switch to the fallback option in week 3 if the KPI is not moving, weekly KPIs and the options considered. In the demo the same brief opens from the seller panel and can be printed or saved as PDF, ready to bring to a seller call.

### 6. Growth mode: healthy sellers still have headroom

<img src="reports/figures/08_growth_headroom.png" alt="Growth headroom of stable sellers by lever">

Most strategic sellers are not in trouble, and they should not wait for a warning to get attention. For the 422 stable sellers, each lever is compared with the top quartile of peers in the same category and segment, and the gap is converted into GMV with the elasticities fitted in step 2. Each seller gets one play on its largest lever, sized on closing half of that gap. Together these plays are worth about VND 18.4bn per four weeks, +12% on the group's current GMV, and 393 sellers have a play worth 5% or more. Price competitiveness and rating are the most common gaps.

This sizing is an association across sellers, not a measured effect, so the right next step is a small pilot with a holdout, the same way as in step 7.

### 7. The follow-up measures uplift honestly

<img src="reports/figures/07_follow_up_uplift.png" alt="Difference-in-differences: playbook vs holdout">

Flagged sellers are split at random into a playbook group and a holdout. In the simulation the true effect is known (+35%); the two-way fixed-effects estimate is **+33% (95% CI +26% to +41%)** and the pre-launch coefficients are flat. This checks that the measurement method works; it is not evidence that any real intervention works. In practice the holdout would be small and time-boxed, agreed with the KAM team.

## The board a KAM would open on Monday

<a href="https://tangocgianhu.github.io/seller-doctor/demo/"><img src="assets/board_orange.png" alt="Seller Doctor triage board"></a>

The [live demo](https://tangocgianhu.github.io/seller-doctor/demo/) is a static page built from the pipeline output: switch between *Recover* and *Grow*, filter by state, category or cause, click a seller to read the diagnosis and the recommended plan with its alternatives, and open the one-page brief.

## A simulated case: eight weeks with one seller

<a href="https://tangocgianhu.github.io/seller-doctor/demo/case.html"><img src="assets/case_simulated.png" alt="Simulated case page: eight weeks with one strategic seller"></a>

The [simulated case](https://tangocgianhu.github.io/seller-doctor/demo/case.html) follows S0538 through the documents the role produces in one cycle, all generated from the same run:

| Week | Document | For |
|---|---|---|
| 40, Monday | Seller health report: who is slipping, money at stake, load per owner team, decisions needed | Team lead |
| 40 | Alignment note with Campaigns, Ads & Livestream: the sellers, what is asked of the team, who does what | Owner team |
| 41 | Six-slide business review: the seller's own numbers, a peer comparison and a clear ask | Seller |
| 42-49 | Weekly tracker against the planned path, with a mid-point check agreed in advance, and a held-out seller with the same problem for comparison | KAM |
| 50 | Results review: uplift vs. holdout across the cohort, plan vs. measured by cause, go / adjust / extend | Leadership |

It ends with a growth play for a healthy account from the same week. Team names and meeting rhythm show how I would run the role; they are assumptions, not a description of any company's process.

## Roadmap: AI-assisted briefs

Today every plan is rule-based. The owner teams write the options once in `config/playbook.yaml`, and the pipeline picks one and fills in the numbers. That is deliberate: every recommendation can be traced to a rule and a figure, and the content belongs to the teams who carry it out.

Once the loop runs on real data, the next step I would propose is a language model for the parts that are about words rather than numbers:

| Layer | Does | Does not |
|---|---|---|
| Models (triage, diagnosis, uplift) | Decide which sellers, why, and how much money | |
| Retrieval over internal knowledge | Find similar past cases, current campaign and voucher rules, notes from earlier seller reviews | Invent policy |
| Language model | Draft the brief and the review deck in the seller's context, summarise past conversations, suggest an option from similar cases with sources | Calculate or change a number |
| KAM | Edits and approves before anything reaches a seller | |

Design rules:

- **Numbers come only from the pipeline.** Generated text refers to them, and a check rejects any figure that is not in the input.
- **Every suggestion cites its source**, such as a past case or a policy page, so the KAM can check it in a click.
- **Seller data stays inside the company**: an internally hosted model or an enterprise agreement, never a public endpoint.
- **Retrieval does not retrain anything.** The learning loop is still the measured uplift that updates the playbook.
- **Judged on use, not on demos**: share of drafts sent with light edits, time saved per brief, and whether uplift holds against rule-based briefs, compared pod by pod.

Phasing: a Streamlit prototype for one pod with AI drafts next to the rule-based ones; an evaluation on acceptance and errors; then integration into the tool the team already uses.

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
  prescribe.py    option choice from the solution library, GMV at stake, priority
  brief.py        one-page seller action brief (markdown and demo)
  growth.py       peer benchmark and growth play for stable sellers
  evaluate.py     randomised holdout, DiD and event study
  viz.py          chart style and figure builders
  case.py         simulated case data for one seller across the eight weeks
  pipeline.py     runs the loop and writes every output
config/playbook.yaml     solution library: options per cause, conditions, commitments
config/growth_plays.yaml growth play per lever
reports/                 figures, triage board, action_plan.csv, growth_opportunities.csv,
                         briefs/, metrics.json
demo/                    static board (index.html, app.js, data.js) and simulated case
                         (case.html, case.js, case_data.js) on GitHub Pages
docs/                    memo, 90-day plan, methodology, market audit template
tests/                   unit tests
```

## What changes with real data

- **Inputs.** Seller-week tables the team already has: sessions, orders, GMV, top-SKU stock, price vs. the cheapest comparable listing, campaign enrolment, delivery days, rating. A competitor price feed and a monthly manual audit of competing stores (template in `docs/market_audit_template.csv`) cover the outside view.
- **Thresholds.** The 70%-for-three-weeks decline rule and the risk cut-offs are starting points to agree with the team, not fixed choices.
- **Causes.** Five signals will not explain everything. Brand-side supply, a competitor launch or the seller's own-site promotions show up as *No single driver* and go to a KAM call before any action.
- **Options.** The conditions that pick an option (segment, how far the signal moved, seller size) and the effort scores are written to be argued over with the owner teams, then edited in YAML.
- **Learning.** After each cohort, measured uplift per option replaces the planning recovery shares, and the ranking updates itself. The growth closure share (50%) is replaced the same way after the first growth pilot.

## Limitations

The data is simulated, so the model fit and the diagnosis accuracy are upper bounds; they show the pipeline is wired correctly, not how well it will do on real sellers. The causal claim in step 4 rests on random assignment; without it, the estimate is only as good as the parallel-trends assumption. Nineteen of the 178 flagged sellers had no planted problem, a false-alarm cost the team would need to agree is acceptable. Option conditions, recovery shares and the growth closure share are assumptions, not estimates; growth upside comes from differences between sellers and may overstate what one seller can gain.

---

Built by **Ta Ngoc Gia Nhu** as an initiative proposal for a Key Strategic Seller / Business Development role. MSc Data Science candidate (VNU-HUS), four years in B2B business development. [LinkedIn](https://www.linkedin.com/in/tangocgianhu/)
