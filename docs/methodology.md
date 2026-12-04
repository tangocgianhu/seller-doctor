# Methodology

## Data

`seller_doctor/simulate.py` builds a weekly panel for 600 sellers over 60 weeks across five categories (Beauty, Electronics, Fashion, Home & Living, Mom & Baby) and three seller segments (Mall Flagship, Mall Official, Preferred+).

GMV is built bottom-up:

```
GMV = sessions × conversion × AOV
```

- **Sessions** depend on the seller's size, a yearly cycle with mega-campaign peaks, price gap vs. the cheapest rival, campaign participation and rating.
- **Conversion** depends on price gap, top-SKU stock-out rate, delivery time and rating.
- **AOV** falls when top SKUs are out of stock.

About 42% of sellers receive one planted shock between weeks 18 and 50 (a price gap opening, stock-outs, dropping out of campaigns, slower delivery or a rating decline) that ramps in over six weeks. "Today" is week 40.

## Seasonal adjustment and the decline event

Each seller's GMV and sessions are divided by a category × week index: the median, across sellers in the category, of each seller's value over its own baseline (weeks 5-16). Using the median keeps a handful of collapsing sellers from distorting the index.

A seller is **in decline** from the week that completes three consecutive weeks below 70% of its adjusted baseline.

## Triage: landmark Cox model

At landmark weeks 20, 24, 28, 32 and 36 we take a snapshot of every seller not yet in decline and compute six features over the previous four weeks, relative to baseline and oriented so higher = worse:

| Feature | Unit |
|---|---|
| Traffic drop | per 10% |
| Price gap vs. cheapest rival | per +5 pts |
| Top-SKU stock-out rate | per +10 pts |
| Campaign participation | per -10 pts |
| Delivery time | per +1 day |
| Rating | per -0.1 star |

The outcome is weeks until decline, censored at 12 weeks or at the data cutoff (week 40, so the model never sees the future). Snapshots are stacked and a Cox proportional hazards model is fitted with errors clustered by seller (`lifelines`). 30% of sellers are held out; concordance is reported on them.

Risk = 1 - S(12 | x). States: **High** ≥ 50%, **Watch** 20-50%, **Stable** below 20%. Sellers already in decline are labelled **In decline** and go straight to diagnosis.

## Diagnosis

**Driver tree.** For a baseline window B (weeks 5-16) and a recent window R (weeks 37-40), with S = adjusted sessions, O = orders, V = adjusted GMV:

```
ln(V_R / V_B) = ln(S_R / S_B) + ln(CR_R / CR_B) + ln(AOV_R / AOV_B)
```

The split is exact, so there is no residual and no ordering problem. Each seller is compared only with itself, which avoids the aggregation bias of pooling a large Mall seller and a small Preferred+ seller into one funnel.

**Operational attribution.** Within-seller OLS regressions (seller fixed effects, clustered errors) on weeks up to 40 estimate how each signal moves log traffic, log conversion and log basket size. A signal's contribution is its coefficient times its observed change between B and R, summed across the three legs. The most negative contribution is the primary cause, provided it exceeds 8 log points; otherwise the seller is marked *No single driver*.

## Prescription

`config/playbook.yaml` maps each cause to an action, owner, effort (1-5), first step, success KPI and a planning recovery share.

```
GMV at stake (4 wks) = 4 × max(baseline weekly GMV - recent weekly GMV, 0)
Recoverable          = at stake × recovery share
Priority             = recoverable / effort
```

## Follow-up

Flagged sellers with a clear cause are randomised 50/50 into playbook and holdout. For the treated group the simulation reverses 55% of the gap to baseline from week 42, ramping in over three weeks.

The estimate is a two-way fixed-effects regression on log(1 + GMV), weeks 32-59:

```
y_it = α_i + λ_t + β · (treated_i × post_t) + ε_it
```

with errors clustered by seller. An event-study version replaces β with one coefficient per week relative to launch (week -1 = 0) to check pre-trends. Because the counterfactual is known in simulation, the estimate is compared with the true average uplift.

## Known limits

- Simulated causes are clean and single; real ones overlap.
- Signals outside the five modelled ones are invisible to the diagnosis.
- Cox proportional hazards is a simplification; a gradient-boosted survival model or a time-varying Cox model is a natural next step once real data shows where it bends.
- Without random assignment, step 4 relies on parallel trends and should be read with the event-study plot next to it.
