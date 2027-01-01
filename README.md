# Delivery delays and customer ratings

Where late delivery hurts customer ratings most on the Olist Brazilian marketplace,
and which fixes to try first.

This is a portfolio study on public data. It was not commissioned by Olist, and the
stakeholder roles in the brief are assumed for the exercise. The data is the Olist
Brazilian E-Commerce dataset from Kaggle, licensed CC BY-NC-SA 4.0 (non-commercial,
credit required). The code here is MIT. Any figure derived from the data keeps the
data's licence. See [DATA-LICENSE.md](DATA-LICENSE.md).

There is also an Excel version of the same analysis:
[`analysis/delivery_ratings.xlsx`](analysis/delivery_ratings.xlsx), with a PivotTable,
a lookup and a chart.

---

## Headline figures

| | |
|---|---|
| On-time delivery rate | 93.23% of 96,470 delivered orders |
| Average delay, late orders only | 10.62 days |
| Low-rating rate (1-2 stars) | 12.81% of 95,824 reviews |
| Rating gap | +53.1 points. 62.4% of late orders are low-rated, against 9.27% of on-time orders |
| Rating gap, adjusted | +49.4 points after matching on route and category |
| Late dispatch rate | 9.03% of orders |
| Late and low-rated orders | 3,982 |

## What the data shows

### 1. Ratings fall off a cliff on the third late day

Arriving early buys almost nothing. The low-rating rate sits near 9% whether an order
lands two weeks early or three days early. Delivering on the promised day costs 12.4%.
One day late is 19.6%, two days 34.3%, three days 50.4%. Past about a week the curve
flattens near 80%, because by then the customer is already lost.

Three days is the operational threshold.

### 2. The carrier owns most of the delay

A late order spends 19.9 extra days in carrier transit compared with the on-time
average, against 2.9 extra days with the seller. 72% of late orders were dispatched on
time: the seller met the shipping limit and the parcel still arrived late. Seller
coaching on its own cannot fix that.

### 3. The damage is concentrated

Ten state routes hold 65.5% of all late, low-rated orders. Two of them need opposite
fixes. SP to RJ is a bad route: 14.3% late on 8,048 orders. SP to SP is a good route at
4.7% late, but 30,313 orders still produce 736 angry customers.

### 4. Performance is volatile rather than declining

There is no steady drift, only shocks. November 2017 (Black Friday) fell to 87.6%
on-time. February and March 2018 were worse at 85.9% and 81.0%, with the low-rating
rate roughly doubling to 21.2%.

### 5. The promise covers the average journey, not the slow one

Every state is promised 9 to 14 more days than its orders actually take, so padding in
plain days does not explain who misses. Across 21 states the late rate moves against the
average buffer (r = -0.70).

What does track lateness is whether the promise covers the route's slow tail. Promised
days minus the time the slowest 10% of orders take correlates -0.94 with the late rate.
Alagoas is promised 33 days on a route whose slowest tenth takes 40, and misses 21% of
the time. Paraná is promised 5 days beyond its own slow tail and misses 4%.

### 6. The complaint itself changes, not just its volume

Among 1-2 star reviews carrying text, 69.8% of late orders blame delivery, against 24.2%
of on-time ones. At the same time product complaints fall to 4.2% from 19.8%.

That crossing is what a correlation cannot give you. If late orders were simply worse
orders, their reviews would complain about everything more. Instead delivery blame rises
2.9 times while product blame drops to a fifth of the on-time level. A placebo on 4-5
star reviews shows the lexicon is not just picking up anger: product mentions there sit
at 1.05% for late orders and 1.21% for on-time ones, which is effectively the same.

One thing nobody asked for turned up here. 852 on-time, low-rated reviews say the parcel
never arrived. The timestamp says delivered on time and the customer says otherwise, so
the on-time baseline already contains delivery failures and every gap in this report is
understated.

### 7. A better promise buys less than expected

Finding 5 implies promise dates should come from each route's own slow tail, so the next
question is what that would be worth. Route percentiles were fitted on orders purchased
before 2018 and scored on 52,777 orders from 2018.

The flat rule currently in use turns out to be roughly p92-equivalent, so it is not
naive. A route-specific p92 rule does beat it on both counts at once (0.3 fewer days
quoted, 92.7% of promises kept against 92.3%, about 206 fewer low-rated orders over
eight months), but the gain is small.

The percentile matters more than the route specificity. Quoting p95 would add 3.2 days
and avoid roughly 924 low-rated orders. That is a trade to put to a sponsor, since the
cost side of it, orders lost at checkout to a longer quoted date, cannot be measured in
this data at all.

## What to do first

| Priority | Action | Reason |
|---|---|---|
| 1 | Audit the carrier on SP to RJ | Highest late, low-rated count of any route (838) on a genuinely bad late rate of 14.3%, so it is not a volume artefact |
| 2 | Escalate any order 2 days past estimate before it reaches 3 | The low-rating rate crosses 50% at day 3, so day 2 is the cheapest point on the curve |
| 3 | Set promise dates from each route's 90th percentile | Promise minus p90 correlates -0.94 with the late rate, and on the five worst states the promise never covered the slow tail |
| 4 | Coach sellers with both high volume and high late dispatch | Only 28% of late orders are a dispatch problem, so this is narrow but real |
| 5 | Improve the SP to SP process rather than its carrier | 4.7% late is already good, so the 736 low-rated orders come from volume and a small rate gain pays most here |

## What this does not prove

The analysis measures that delay is associated with low ratings. It is not an experiment
and does not show the delay caused the rating. An order that arrives late may also have
been damaged, out of stock or wrongly described.

The adjusted figure is the best defence available here. Repeating the comparison inside
243 route by category strata and reweighting to the on-time case mix moves the gap from
53.1 to 49.4 points, so case mix explains little of it.

---

## Two analyses the brief did not ask for

The brief stops at association, which leaves the obvious question ("how do you know the
delay caused it?") unanswered by the KPIs. These two go at it from different directions.

### Review text as evidence of mechanism

`scripts/text_evidence.py`

About 41% of reviews carry free text, in Portuguese. The script normalises it (NFKD with
combining marks stripped, so *atrasado* and *atrazado* both match) and applies three
hand-built regex lexicons: delivery complaints, product complaints, and explicit claims
that nothing arrived. Bare *prazo* and *entrega* are excluded on purpose, since "dentro
do prazo" and "entrega rápida" are praise.

The design is a double dissociation. One complaint type rising could mean anything, but
delivery blame rising while product blame falls is hard to explain by late orders simply
being worse orders. The placebo on 4-5 star reviews is the control.

A stratified sample goes to `outputs/text_sample.txt` for manual checking. On a
hand-checked sample of 20, every flagged review was a genuine delivery complaint, but
roughly a third of real complaints were missed through misspellings and slang. The
published rates are therefore lower bounds, and the comparison assumes the miss rate is
similar on both sides. The lexicon was frozen before that sample was read a second time,
so it is not tuned to the reviews used to judge it.

### Counterfactual promise dates

`sql/03_policy.sql`

This asks what would have happened under a different promise rule. Percentiles from p85
to p95 of actual delivery time are computed per route, fitted only on orders purchased
before 2018, then applied to 2018 orders, so no policy is graded on the data that
defined it. Routes with fewer than 50 training orders fall back to their destination
state, then to a national percentile (route 49,552 orders, state 3,164, national 61).

Ratings are predicted from a delay-response curve also learned on the training period.
The calibration check is the one that matters: replaying the rule actually in use through
the model predicts a 13.44% low-rating rate against 13.37% observed, out of sample. That
0.07-point error is asserted as an invariant.

Three assumptions hold it up, and any of them could overturn it:

1. Ratings respond to the missed promise rather than to elapsed time in itself.
2. Delivery times stay the same when promises change. They probably would not, since
   seller shipping limits derive from the promise date, so a longer promise may invite
   later dispatch.
3. Conversion cost is zero. It is not, and it cannot be estimated here, because the data
   holds no browsing or basket events. A longer quoted date therefore has no measurable
   downside in the model and an obvious one in reality.

---

## Running it

No third-party packages. Python 3.9+ and the `sqlite3` CLI are enough.

```bash
# 1. Put the nine Kaggle CSVs in data/raw/
# 2. Load them into SQLite (about 1.55M rows, 20 seconds)
python -I scripts/load.py --raw data/raw --db olist.db

# 3. Data quality checks. Read these before trusting any KPI
sqlite3 olist.db < sql/00_checks.sql

# 4. Build the analysis layer
sqlite3 olist.db < sql/01_build.sql

# 5. Classify review text into delivery / product / non-receipt claims
python -I scripts/text_evidence.py --db olist.db

# 6. Simulate alternative promise-date rules, fitted pre-2018, tested on 2018
sqlite3 olist.db < sql/03_policy.sql

# 7. Export every published figure and assert the invariants
python -I scripts/export.py --db olist.db

# 8. Split the metrics into per-dataset CSVs for the dashboard
python -I scripts/make_csv.py
```

Steps 5 and 6 feed queries that step 7 exports, so they have to run first.

Step 7 fails loudly if any of the 19 invariants breaks, so a bad build cannot reach the
dashboard. Two clean rebuilds produce byte-identical `outputs/metrics.json`.

### Layout

```
data/raw/                 the nine Kaggle CSVs (not committed)
scripts/load.py           CSV to SQLite, raw layer, everything TEXT
scripts/queries.py        single source of truth for every published figure
scripts/export.py         runs the queries, writes metrics.json and 02_kpis.sql, checks invariants
scripts/make_csv.py       splits metrics.json into one CSV per dashboard dataset
scripts/text_evidence.py  Portuguese review text to delivery / product / non-receipt flags
scripts/check_look.py     validates the theme palette for contrast and colour distance
scripts/make_workbook.py  builds the Excel companion (Windows with Excel only)
sql/00_checks.sql         data quality checks
sql/01_build.sql          the analysis layer (review_dedup, order_attr, fact_delivery, ...)
sql/02_kpis.sql           GENERATED. Do not edit; edit scripts/queries.py
sql/03_policy.sql         counterfactual promise-date rules, split on purchase date
outputs/                  metrics.json and outputs/csv/*.csv
dashboard/                the dashboard page source
analysis/                 delivery_ratings.xlsx
```

`sql/02_kpis.sql` and the dashboard data are both generated from `scripts/queries.py`, so
the dashboard cannot drift from the SQL. Every raw column loads as TEXT and is typed in
SQL, which keeps the raw layer a faithful copy of the source files.

### Theme

The dashboard uses an indigo palette, stored as a `dash/look` document and kept in
`dashboard/look.json`. The page names no colour of its own: every rule uses a token and
the charts take the palette, so the theme can be swapped without touching the page.

Status colours stay outside the palette. Late and low-rated values keep a red, so the one
thing the page exists to signal cannot be confused with decoration.

```bash
python -I scripts/check_look.py dashboard/look.json
```

That checks WCAG contrast for every text and status colour on both page and card
backgrounds, that each chart colour clears 3:1 against the card, and that no two chart
colours sit closer than about 18 CIELAB delta-E. Light and dark both pass.

### The Excel companion

`analysis/delivery_ratings.xlsx` holds the same analysis as a workbook, for anyone who
would rather pivot the numbers than read a dashboard.

| Sheet | Contents |
|---|---|
| Read me | Source, licence, sheet guide, and the marketplace totals as live formulas |
| Routes | 408 seller-state to customer-state pairs as an Excel table, `tblRoutes` |
| Pivot | A PivotTable over `tblRoutes`, filterable by destination state |
| Lookup | Pick an origin and destination; INDEX/MATCH pulls that route's scorecard |
| Delay bands | The cliff, as a column chart |

Two choices in it are deliberate. The pivot's rates are calculated fields
(`late_orders/orders`) rather than an average of the per-route rates, because averaging
rates would weight a 12-order route the same as a 30,000-order one. The lookup matches on
a composite key (`seller_state & "|" & customer_state`) through INDEX/MATCH rather than
VLOOKUP, so it can read leftward and survives a column moving.

The workbook covers the 95,195 single-seller orders that carry one route, against the
dashboard's 96,470 delivered orders. The Read me sheet states that difference.

```bash
python -I scripts/make_workbook.py --db olist.db --out analysis/delivery_ratings.xlsx
```

It drives Excel through COM, so the PivotTable in the saved file is a real pivot part
rather than a formatted range. That is the one step here needing Windows with Excel
installed. The built workbook is committed, so rebuilding it is optional.

---

## Definitions

| Term | Definition |
|---|---|
| On time | Delivery date on or before the estimated date, compared as whole dates |
| Delay days | Delivery date minus estimated date, in whole days. Negative is early |
| Low rating | A review scoring 1 or 2 |
| Rating gap | Low-rating rate of late orders minus that of on-time orders |
| Late dispatch | Handed to the carrier after the latest shipping limit on the order's items |
| Route | Seller state to customer state, single-seller orders only |
| p90 actual days | The time the slowest 10% of a state's orders actually take |
| Promise minus p90 | Promised days beyond that. Negative means the promise never covered the slow tail |
| Blames delivery | A 1-2 star review whose text matches the delivery-complaint lexicon |
| Claims non-receipt | Review text explicitly saying the parcel never arrived |
| Promises kept | On-time rate a simulated promise rule would have achieved on 2018 orders |

### The decisions behind them

**D1. Dates, not timestamps.** `order_estimated_delivery_date` always carries a 00:00:00
time, so comparing timestamps would mark a parcel handed over at 2pm on the promised day
as 14 hours late. The on-time rate would read 91.89% instead of 93.23%. That 1.34-point
difference is an artefact of the comparison and covers most of the 1,292 orders that
arrived on the promised day. Whole dates match what a customer means by "it arrived when
you said".

**D2. One review per order.** 547 orders carry more than one review, and 789 review IDs
appear against several orders. The latest review per order is kept, ordered by creation
date, then answer timestamp, then review ID.

**D3. Single-seller orders for attribution.** 1,275 delivered orders involve more than
one seller and cannot be attributed to one seller or route. They are excluded from the
seller and route rankings and kept in every portfolio-level KPI.

**D4. Out-of-sequence timestamps become unknown.** 1,350 orders show carrier pickup
before payment approval and 23 show delivery before pickup. Those stage durations are
recorded as NULL rather than as negative days, which would quietly drag the stage
averages down.

### Minimum counts

Routes need 200 delivered orders, sellers 50, categories 500, states 300. Without a
floor, a seller with three orders and three complaints tops any rate ranking by chance.
All four thresholds are declared together at the top of `scripts/queries.py`.

---

## Scope and data quality

96,470 of 99,441 source orders are analysed. Every excluded order is counted and
reported rather than dropped.

| Reason | Orders |
|---|---|
| shipped (not yet delivered) | 1,107 |
| canceled | 625 |
| unavailable | 609 |
| invoiced | 314 |
| processing | 301 |
| delivered but no delivery date | 8 |
| created | 5 |
| approved | 2 |

Other facts that qualify the numbers:

- 646 delivered orders have no review. They are excluded from rating figures only.
- 775 orders have no line items, so they have no seller, route or category.
- 610 products have no category name. Their orders are grouped as `unknown`.
- The reviews file has 104,719 lines but 99,224 records, because review comments contain
  embedded newlines. Counting lines overstates reviews by 5,495.
- Orders purchased in September and October 2018 (20 orders) have no delivered status in
  this extract. The monthly trend ends at August 2018 rather than showing a false
  collapse.

### Limits

- **Cancelled orders are invisible to the rating analysis.** A customer who gave up and
  cancelled never left a delivery review, so the true cost of delay is understated.
- **No per-order lateness prediction.** Out of scope by the brief, and this data could
  not support it honestly without a time-aware split.
- **Reviews are not a random sample.** 99.3% of delivered orders have one, which is high,
  but unhappy customers may still review at a different rate from happy ones.
- **The state correlations rest on 21 points.** They are descriptive. No significance is
  claimed, and states differ in distance, volume and carrier mix.
- **The text lexicon misses complaints.** Every rate derived from review text is a lower
  bound, and the comparison assumes misses are spread similarly across late and on-time
  reviews. Only 41% of reviews carry text at all.
- **The policy simulation is a counterfactual.** It assumes delivery times stay fixed
  when promises change, and it cannot price the orders a longer quoted date would cost at
  checkout.
- **The data is historical and Brazilian**, September 2016 to August 2018. The figures
  describe that marketplace in that period. They should not be presented as applying to
  India or to any current operation.

---

## Requirements coverage

| ID | Requirement | Where |
|---|---|---|
| FR1 | Join orders, items, reviews, customers, sellers, products | `sql/01_build.sql`, `fact_delivery` |
| FR2 | Flag on time / late with days of delay | `fact_delivery.is_late`, `.delay_days` |
| FR3 | KPIs by month, route, seller, category | `monthly`, `routes`, `sellers`, `categories` |
| FR4 | Low-rating rate by delay band | `delay_bands`, `delay_curve` |
| FR5 | Rank sellers and routes by late, low-rated orders | `routes`, `sellers`, `concentration` |
| FR6 | Split delivery time into seller and carrier stages | `stages`, `blame`, `excess_stage` |
| NFR1 | Dashboard totals match the SQL | One source of truth, plus 19 asserted invariants |
| NFR2 | Anyone can rebuild from these instructions | Stdlib only, eight commands above |
| NFR3 | Each KPI shows its definition and order count | Every dashboard tile, and the definitions panel |
| NFR4 | A new viewer names the worst route within a minute | Named in the opening sentence |

Beyond the brief: mechanism evidence from review text (`scripts/text_evidence.py`,
`text_blame`, `text_placebo`) and the counterfactual promise-date policy
(`sql/03_policy.sql`, `policy_frontier`).

### User stories

| Story | Accepted when | Status |
|---|---|---|
| Head of Operations: on-time trend | Monthly rate and order count shown, incomplete months marked | Met. Low-volume months are drawn as hollow points, and anything after August 2018 is excluded |
| Logistics manager: routes ranked | Routes show late orders and delay, filterable by state | Met. Route table carries rate and count, with seller-state and destination-state filters |
| Seller manager: seller scorecard | Sellers below a stated minimum are excluded | Met. 50-order minimum, stated on the page |
| Customer experience: ratings by delay length | Each band shows low-rating rate and review count | Met. Delay band table carries both columns |

The route filter applies to the table only, so the concentration chart beside it stays
portfolio-wide and its shares still add to 100%. Filtered counts were reconciled against
both `outputs/csv/routes.csv` and the database: SP as origin gives 21 routes and 3,029
late, low-rated orders, RJ as destination gives 6 and 1,045.

One gap is worth naming. Seller IDs are opaque hashes, because the source data carries no
seller names.
