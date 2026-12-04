# Seller Doctor: one-page memo

**To:** Head of Key Strategic Sellers, Business Development
**From:** Ta Ngoc Gia Nhu
**Re:** A weekly early-warning and root-cause routine for strategic sellers

## The problem

Strategic sellers carry a large share of marketplace GMV, and competing platforms are actively courting them. When one of them starts to slip, the first signal we usually act on is a monthly GMV report. By then the decline has run for weeks, the cause is harder to reconstruct, and the conversation with the seller starts from a defensive position.

Two habits make this worse. Portfolio totals smooth over individual sellers, so a 15% soft quarter can hide a group of sellers that have lost a third of their business. And when a decline is spotted, the follow-up is often generic ("push a voucher") because nobody has separated traffic problems from conversion or stock problems.

## The proposal

A weekly loop with four steps, each with a clear owner:

1. **Triage (Monday).** Every strategic seller is compared with its own seasonally adjusted baseline. A risk model flags sellers likely to fall into a sustained decline within 12 weeks.
2. **Diagnose.** For each flagged seller, the GMV change is split into traffic, conversion and basket size, and traced to five operational signals: price gap vs. the cheapest rival listing, top-SKU stock-outs, campaign participation, delivery time and rating.
3. **Prescribe.** A shared playbook maps each cause to an action, the owning team (Pricing & Vouchers, Fulfilment, Campaigns & Ads, Logistics, KAM) and a success KPI. Actions are ranked by GMV at stake per unit of effort.
4. **Follow up.** A small random holdout lets us measure what each action actually recovers, and those measurements replace our planning assumptions.

## What the demo shows

The repository runs the loop on 600 synthetic sellers. On that data the risk model ranks held-out sellers with a concordance of 0.73, the diagnosis recovers the planted cause for 157 of 159 flagged sellers, and the follow-up recovers a planted +35% uplift as +33% (95% CI +26% to +41%). These numbers show the pipeline is sound; they are not forecasts for real sellers.

## What I would need

- Read access to seller-week tables already used for reporting (traffic, orders, GMV, stock, campaign enrolment, delivery, rating) and a competitor price feed if one exists.
- One KAM pod willing to run a 6-week pilot on its portfolio.
- 30 minutes a week with each owner team to agree the playbook entries and effort scores.

## How we would know it works

- Median weeks between first warning and KAM contact, compared with the current process.
- Share of flagged sellers with an agreed action within 7 days.
- Measured GMV uplift vs. holdout per action type after one cohort.
- False-alarm rate the KAM team considers acceptable.

## Risks

- **Alert fatigue.** Mitigated by a weekly cap on new High flags per KAM and a short "why flagged" line on every card.
- **Over-trusting the diagnosis.** Sellers with no clear driver go to a call before any action, and every action has a named KPI that can prove it wrong.
- **Holdouts feel unfair to sellers.** Keep them small, time-boxed and limited to lower-risk actions; never hold out a seller in acute decline.
