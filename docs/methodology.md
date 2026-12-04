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

**Secondary cause.** Besides the primary cause, the next most negative contribution is reported as *also watch* if it exceeds 4 log points. A price-gap secondary is dropped when the seller is still cheaper than its rivals.

**Option choice.** `config/playbook.yaml` holds two or three options per cause. Each option has conditions (`when`), a short reason, effort (1-5), a planning recovery share, what the seller commits, what the platform provides and the first step. Conditions can use:

| Condition | Meaning |
|---|---|
| `segment_in` | seller segment, e.g. Mall only |
| `state_in` | triage state |
| `min_worsening`, `max_worsening` | how far the cause's signal moved the wrong way since baseline |
| `min_base_gmv_wk` | seller size |
| `max_oos_now` | current top-SKU stock-out rate, e.g. no Brand Day while stock is short |
| `traffic_led` | the loss is in traffic (≤ -10 log points) while conversion holds (≥ -5) |

The first option whose conditions all hold is recommended; the last option has no conditions, so every seller gets one. The others are listed as alternatives, marked as fitting or not. Options tagged `role: bridge` are quick parallel actions added next to the main plan. The co-funded ads bridge uses `traffic_led`: paid traffic is only worth buying when shoppers who arrive still convert. Exposure is always bought through labelled ads and placements; search and recommendation ranking are not touched.

```
GMV at stake (4 wks) = 4 × max(baseline weekly GMV - recent weekly GMV, 0)
Recoverable          = at stake × recovery share of the chosen option
Priority             = recoverable / effort
```

**Action brief.** For the top sellers by priority, `seller_doctor/brief.py` writes a one-page brief: the ask, the situation, the plan, a 30-day timeline (week 3 switches to the best-fitting alternative if the KPI is flat), weekly KPIs and options considered. The weekly GMV target is recent GMV plus the recovery share of the gap.

## Growth mode

For sellers in the Stable state, each of the five levers is compared with the top quartile of peers in the same category × segment (the 75th percentile where higher is better, the 25th where lower is better). The gap is converted into log GMV with the elasticity of that signal summed across traffic, conversion and basket from the diagnosis step:

```
gain_k   = max(elasticity_k × (target_k - now_k), 0)
play     = lever with the largest gain
upside   = recent weekly GMV × (exp(0.5 × gain_play) - 1) × 4
```

Only one play per seller is sized, and only half of its gap is assumed closed, so levers are not stacked. Full headroom across all levers is capped at +60% and shown for context only. Plays per lever are in `config/growth_plays.yaml`; a lever can have variants for specific sellers, such as a Brand Day instead of the standard campaign plan for large flagship stores. Because targets come from other sellers, the sizing is an association and should be tested with a holdout before it is relied on.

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
- Option conditions, recovery shares and the growth closure share are planning assumptions.
- Without random assignment, step 4 relies on parallel trends and should be read with the event-study plot next to it.
