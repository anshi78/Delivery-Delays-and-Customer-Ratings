# Delivery delays and customer ratings

Where late delivery hurts customer ratings most on the Olist Brazilian marketplace,
and which fixes to try first.

A portfolio study on public data. **Not work commissioned by Olist.** The stakeholder
roles in the BRD are assumed for the case study and should be described that way in
any interview. Data is Olist Brazilian E-Commerce from Kaggle, licensed
CC BY-NC-SA 4.0 — non-commercial use, credit required. Code is MIT; every figure
derived from the data inherits the data's licence. See [DATA-LICENSE.md](DATA-LICENSE.md).

**Excel companion:** [`analysis/delivery_ratings.xlsx`](analysis/delivery_ratings.xlsx) —
the same analysis as a workbook, with a PivotTable, a lookup and a chart.

---

## Headline findings

| | |
|---|---|
| **On-time delivery rate** | 93.23% of 96,470 delivered orders |
| **Average delay, late orders only** | 10.62 days |
| **Low-rating rate** (1–2 stars) | 12.81% of 95,824 reviews |
| **Rating gap** | **+53.1 points** — 62.4% of late orders are low-rated against 9.27% of on-time orders |
| **Rating gap, adjusted** | **+49.4 points** after matching on route and category |
| **Late dispatch rate** | 9.03% of orders |
| **Late *and* low-rated orders** | 3,982 — the population this project exists to shrink |

**1. Ratings fall off a cliff on the third late day.** Arriving early buys almost
nothing: the low-rating rate is flat near 9% whether an order lands two weeks early
or three days early. Delivering on the promised day costs 12.4%. Then one day late
is 19.6%, two days 34.3%, three days 50.4%. Past about a week the curve flattens near
80% — extra lateness does little further damage because the customer is already lost.
*The operational threshold is three days, and it is worth defending hard.*

**2. The carrier owns the delay, not the seller.** A late order spends 19.9 extra days
in carrier transit against the on-time average, and only 2.9 extra days with the
seller. **72% of late orders were dispatched on time** — the seller met the shipping
limit and the parcel still arrived late. Seller coaching alone cannot fix this.

**3. The damage is highly concentrated.** Ten state routes hold **65.5%** of all late,
low-rated orders. Two of them need opposite fixes: SP → RJ is a genuinely bad route
(14.3% late on 8,048 orders); SP → SP is a good route (4.7% late) whose sheer volume
of 30,313 orders still produces 736 angry customers.

**4. Performance is volatile, not declining.** No steady drift — shocks instead.
November 2017 (Black Friday) fell to 87.6% on-time; February and March 2018 were worse
at 85.9% and 81.0%, with the low-rating rate roughly doubling to 21.2%.

**5. The promise covers the average journey, not the slow one.** Every state is
promised 9–14 more days than its orders actually take, and padding in plain days does
not explain who misses — across 21 states the late rate moves *against* the average
buffer (r = −0.70). What tracks lateness is whether the promise covers the route's slow
tail: promised date minus the time the slowest 10% of orders take correlates −0.94 with
the late rate. Alagoas is promised 33 days on a route whose slowest tenth takes 40 and
misses 21% of the time; Paraná is promised 5 days beyond its own slow tail and misses 4%.

**6. The customers say what went wrong, and the complaint itself moves.** Among 1–2 star
reviews carrying text, **69.8% of late orders blame delivery** against 24.2% of on-time
ones — and in the same breath **product complaints fall to 4.2%** from 19.8%. That
crossing is the part a correlation cannot supply. If late orders were simply worse orders,
their reviews would complain about *everything* more; instead delivery blame rises 2.9×
while product blame drops to a fifth of the on-time level. A placebo on 4–5 star reviews
confirms the lexicon is not just detecting anger: product mentions there sit at 1.05% for
late orders and 1.21% for on-time ones — effectively identical.
*And a finding nobody asked for:* **852 on-time, low-rated reviews say the parcel never
arrived.** The timestamp says delivered on time; the customer says otherwise. The on-time
baseline already contains delivery failures, so every gap in this report understates the
true effect.

**7. A better promise is worth less than it looks, and the current rule is better than it
looks.** Finding 5 says promise dates should come from each route's own slow tail, so the
obvious next question is what that would actually buy. Simulating it — route percentiles
fitted on orders purchased before 2018, scored only on 52,777 orders from 2018 — the flat
rule in use turns out to be roughly **p92-equivalent**, not naive. A route-specific p92
rule does strictly dominate it (0.3 fewer days quoted, 92.7% kept against 92.3%, about 206
fewer low-rated orders over eight months), but the gain is small. The real lever is the
*percentile*, not the route specificity: p95 would quote 3.2 more days for roughly 924
fewer low-rated orders. That is a trade to put to a sponsor — more days quoted against
fewer angry customers — not a recommendation, because the cost side of it (orders lost at
checkout to a longer quoted date) cannot be measured in this data at all.

### What to do first

| Priority | Action | Why this, and why now |
|---|---|---|
| 1 | Audit the carrier on **SP → RJ** | Highest late, low-rated count (838) of any route, and a genuinely bad late rate (14.3%), not just a volume artefact |
| 2 | Defend the **3-day threshold** — escalate any order 2 days past estimate before it reaches 3 | The low-rating rate crosses 50% at day 3; intervening at day 2 is the cheapest point on the curve |
| 3 | Set promise dates from each route's **90th percentile**, not a flat national rule | The promise-minus-p90 gap correlates −0.94 with the late rate; on the five worst states the promise never covered the slow tail |
| 4 | Coach the small set of sellers with **high volume and high late dispatch** | Only 28% of late orders are a dispatch problem, so this is a narrow but real fix |
| 5 | Fix **SP → SP** process, not its carrier | 4.7% late is good; the 736 low-rated orders come from volume, so a small rate improvement pays most here |

**A caution to carry into any presentation.** This measures that delay *is associated
with* low ratings. It is not an experiment and does not prove the delay caused the
rating: an order that arrives late may also have been damaged, out of stock or wrongly
described. The adjusted figure is the best available defence — repeating the comparison
inside 243 route × category strata and reweighting to the on-time case mix only moves
the gap from 53.1 to 49.4 points, so case mix explains little of it.

---

## Two analyses the brief did not ask for

The BRD stops at association. Both of these were added because the obvious interview
question — *"how do you know the delay caused it?"* — has no answer inside the KPIs.

### Review text as mechanism evidence (`scripts/text_evidence.py`)

Roughly 41% of reviews carry free text, in Portuguese. The script normalises it
(NFKD, combining marks stripped, so *atrasado* and *atrazado* both match) and applies
three hand-built regex lexicons: delivery complaints, product complaints, and explicit
non-receipt claims. Bare *prazo* and *entrega* are deliberately excluded — *"dentro do
prazo"* and *"entrega rápida"* are praise, not complaint.

The design is a **double dissociation**, not a single rate. One complaint type rising
could be anything; delivery blame rising *while product blame falls* is hard to explain
by "late orders are worse orders". The placebo on 4–5 star reviews is the control.

A stratified sample is written to `outputs/text_sample.txt` for manual checking.
On a hand-checked sample of 20, every flagged review was a genuine delivery complaint
(precision 20/20) but about a third of real complaints were missed through misspellings
and slang. The published rates are therefore **lower bounds**, and the comparison assumes
the miss rate is similar on both sides. The lexicon was frozen before that sample was read
through a second time, to avoid tuning it to the reviews being used to judge it.

### Counterfactual promise dates (`sql/03_policy.sql`)

What would have happened under a different promise rule. Percentiles (p85 to p95) of
actual delivery time are computed per route, **fitted only on orders purchased before
2018**, and applied to 2018 orders — so no policy is graded on the data that defined it.
Routes with fewer than 50 training orders fall back to their destination state, then to a
national percentile (route 49,552 / state 3,164 / national 61 orders).

Ratings are predicted from a delay-response curve also learned on the training period
only. The calibration check is the one that matters: replaying the rule **actually in
use** through the model predicts a 13.44% low-rating rate against 13.37% observed, out of
sample — a 0.07-point error, asserted as an invariant.

Three assumptions it rests on, each of which could overturn it:

1. Ratings respond to the *missed promise*, not to elapsed time in itself.
2. Delivery times do not change when promises do. They probably would: seller shipping
   limits are derived from the promise date, so a longer promise may invite later dispatch.
3. Conversion cost is zero. It is not, and it cannot be estimated here — the data has no
   browsing or basket events, so a longer quoted date has no measurable downside in this
   model while having an obvious one in reality.

---

## Running it

No third-party packages. Python 3.9+ and the `sqlite3` CLI are all you need.

```bash
# 1. Put the nine Kaggle CSVs in data/raw/
# 2. Load them into SQLite (~1.55M rows, about 20 seconds)
python -I scripts/load.py --raw data/raw --db olist.db

# 3. Data quality checks — read these before trusting any KPI
sqlite3 olist.db < sql/00_checks.sql

# 4. Build the analysis layer
sqlite3 olist.db < sql/01_build.sql

# 5. Export every published figure, and assert the invariants
python -I scripts/export.py --db olist.db

# 6. Classify review text (Portuguese) into delivery / product / non-receipt claims
python -I scripts/text_evidence.py --db olist.db

# 7. Simulate alternative promise-date rules, fitted pre-2018 and tested on 2018
sqlite3 olist.db < sql/03_policy.sql

# 8. Split the metrics into per-dataset CSVs for the dashboard
python -I scripts/make_csv.py
```

Steps 6 and 7 feed queries that step 5 exports, so a full rebuild runs 1-4, then 6 and 7,
then 5 and 8.

Step 5 fails loudly if any of the 19 invariants breaks, so a bad build cannot reach the
dashboard. Two clean rebuilds produce byte-identical `outputs/metrics.json`.

### Theme

The dashboard wears an **Indigo** look (blue-violet), stored as a `dash/look` document and
kept in `dashboard/look.json`. The page itself names no colour — every rule uses a
dashboard token and the charts take the look's palette — so the theme can be changed or
removed later without touching the page.

Status colours are deliberately *not* violet. Late and low-rated values keep a red
(`bad`), so the one thing the page exists to signal stays distinguishable from the
decorative palette. `scripts/check_look.py` verifies the palette before it ships:

```bash
python -I scripts/check_look.py dashboard/look.json
```

It checks WCAG contrast for every text and status colour on both the page and card
backgrounds, that each chart colour clears 3:1 against the card, and that no two chart
colours sit closer than ~18 CIELAB ΔE. Both light and dark pass.

### The Excel companion

`analysis/delivery_ratings.xlsx` is the same analysis in a workbook, for readers who
would rather pivot the numbers themselves than read a dashboard.

| Sheet | What it is |
|---|---|
| Read me | Source, licence, sheet guide, and the marketplace totals as live formulas |
| Routes | 408 seller-state → customer-state pairs as an Excel table, `tblRoutes` |
| Pivot | A PivotTable over `tblRoutes`, filterable by destination state |
| Lookup | Pick an origin and destination; INDEX/MATCH pulls that route's scorecard |
| Delay bands | The cliff, as a column chart |

Two decisions in it are worth defending in an interview. The pivot's rates are
**calculated fields** (`late_orders/orders`), not an average of the per-route rates —
averaging rates would weight a 12-order route the same as a 30,000-order one. And the
lookup is a two-criteria match on a composite key (`seller_state & "|" & customer_state`)
through INDEX/MATCH rather than VLOOKUP, so it reads leftward and does not break when a
column moves.

The workbook covers the **95,195** single-seller orders that carry one route, against the
dashboard's 96,470 delivered orders. That difference is stated on the Read me sheet rather
than left for someone to discover.

```bash
python -I scripts/make_workbook.py --db olist.db --out analysis/delivery_ratings.xlsx
```

It drives Excel itself through COM, so the PivotTable in the saved file is a genuine pivot
part and not a formatted range. That means it needs Windows with Excel installed — the
only step in this project that is not pure stdlib Python. The built workbook is committed,
so rebuilding it is optional.

### Layout

```
data/raw/          the nine Kaggle CSVs (not committed)
scripts/load.py    CSV -> SQLite, raw layer, everything TEXT
scripts/queries.py single source of truth for every published figure
scripts/export.py  runs the queries, writes metrics.json + 02_kpis.sql, checks invariants
scripts/make_csv.py splits metrics.json into one CSV per dashboard dataset
scripts/text_evidence.py  Portuguese review text -> delivery / product / non-receipt flags
scripts/check_look.py     validates the theme palette for contrast and colour distance
sql/00_checks.sql  data quality checks
sql/01_build.sql   the analysis layer (review_dedup, order_attr, fact_delivery, ...)
sql/02_kpis.sql    GENERATED - do not edit, edit scripts/queries.py
sql/03_policy.sql  counterfactual promise-date rules, train/test split on purchase date
scripts/make_workbook.py  builds the Excel companion (Windows + Excel only)
outputs/           metrics.json and outputs/csv/*.csv
dashboard/         the dashboard page source
analysis/          delivery_ratings.xlsx, the Excel companion
```

`sql/02_kpis.sql` and the dashboard are both generated from `scripts/queries.py`, so the
dashboard cannot drift from the SQL (NFR1). Every raw column is loaded as TEXT and typed
in SQL, so the raw layer stays a faithful copy of the source files.

---

## Definitions

| Term | Definition |
|---|---|
| On time | Delivery date on or before the estimated date, compared as **whole dates** |
| Delay days | Delivery date minus estimated date, in whole days; negative is early |
| Low rating | A review scoring 1 or 2 |
| Rating gap | Low-rating rate of late orders minus that of on-time orders |
| Late dispatch | Handed to the carrier after the latest shipping limit on the order's items |
| Route | Seller state → customer state, **single-seller orders only** |
| p90 actual days | The time the slowest 10% of a state's orders actually take |
| Promise minus p90 | Promised days beyond that; negative means the promise never covered the slow tail |
| Blames delivery | A 1–2 star review whose text matches the delivery-complaint lexicon |
| Claims non-receipt | Review text explicitly saying the parcel never arrived |
| Promises kept | On-time rate a simulated promise rule would have achieved on 2018 orders |

### The decisions behind those definitions

**D1 — dates, not timestamps.** `order_estimated_delivery_date` always carries a
00:00:00 time. Comparing timestamps would mark a parcel handed over at 2pm on the
promised day as 14 hours late. On-time rate would read 91.89% instead of 93.23% —
a 1.34-point artefact of the comparison, not of performance, covering most of the 1,292
orders that arrived on the promised day. The whole-date comparison matches what a
customer means by "it arrived when you said".

**D2 — one review per order.** 547 orders carry more than one review and 789 review IDs
appear against several orders. The latest review per order is kept, by creation date,
then answer timestamp, then review ID.

**D3 — single-seller orders for attribution.** 1,275 delivered orders involve more than
one seller and cannot be attributed to one seller or one route. They are excluded from
the seller and route rankings and kept in every portfolio-level KPI.

**D4 — out-of-sequence timestamps become unknown, not negative.** 1,350 orders show
carrier pickup before payment approval and 23 show delivery before pickup. Those stage
durations are recorded as NULL rather than as negative days, which would silently drag
down the stage averages.

### Minimum counts

Routes need 200 delivered orders, sellers 50, categories 500, states 300. Without a
floor, a seller with three orders and three complaints tops any rate ranking by chance.
All thresholds are declared in one place at the top of `scripts/queries.py`.

---

## Scope and data quality

96,470 of 99,441 source orders are analysed. Every excluded order is counted and
reported rather than dropped:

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

- **646** delivered orders have no review; they are excluded from rating figures only.
- **775** orders have no line items, so they have no seller, route or category.
- **610** products have no category name; their orders are grouped as `unknown`.
- The reviews file has **104,719 lines but 99,224 records** — review comments contain
  embedded newlines. Line-counting overstates reviews by 5,495.
- **Right censoring.** Orders purchased in September and October 2018 (20 orders) have
  no delivered status in this extract. The monthly trend ends August 2018 rather than
  showing a false collapse.

### Limits worth stating out loud

- **Cancelled orders are invisible to the rating analysis.** A customer who gave up and
  cancelled never left a delivery review, so the true cost of delay is understated here.
- **No per-order lateness prediction.** Out of scope by the BRD, and this data could not
  support it honestly without a time-aware split.
- **Reviews are not a random sample.** 99.3% of delivered orders have one, which is high,
  but unhappy customers may still review at a different rate from happy ones.
- **The state correlations rest on 21 points.** They are descriptive, not inferential:
  no significance is claimed, and states differ in distance, volume and carrier mix.
- **The text lexicon is recall-limited.** Every rate derived from review text is a lower
  bound, and the late/on-time comparison assumes misses are distributed similarly on both
  sides. Only 41% of reviews carry text at all.
- **The policy simulation is a counterfactual, not a forecast.** It assumes delivery times
  stay fixed when promises change, and it cannot price the orders a longer quoted date
  would cost at checkout. Treat the frontier as a trade to discuss, not a plan to execute.
- **Historical and Brazilian**, September 2016 to August 2018. The figures describe that
  marketplace in that period and should not be presented as applying to India or to any
  current operation.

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
| — | *Beyond the brief:* mechanism evidence from review text | `scripts/text_evidence.py`, `text_blame`, `text_placebo` |
| — | *Beyond the brief:* counterfactual promise-date policy | `sql/03_policy.sql`, `policy_frontier` |
| NFR1 | Dashboard totals match the SQL | One source of truth + 19 asserted invariants |
| NFR2 | Anyone can rebuild from these instructions | Stdlib only, six commands above |
| NFR3 | Each KPI shows its definition and order count | Every dashboard tile; definitions panel |
| NFR4 | A new viewer names the worst route within a minute | Named in the opening sentence |

### User stories

| Story | Accepted when | Status |
|---|---|---|
| Head of Operations: on-time trend | Monthly rate and order count shown, incomplete months marked | Monthly chart; low-volume months drawn as hollow points, post-Aug-2018 excluded |
| Logistics manager: routes ranked | Routes show late orders and delay, filterable by state | Met — route table with both rate and count, plus seller-state and destination-state filters |
| Seller manager: seller scorecard | Sellers below a stated minimum are excluded | 50-order minimum, stated on the page |
| Customer experience: ratings by delay length | Each band shows low-rating rate and review count | Delay band table, both columns present |

The route table filters by seller state and destination state; the filter applies to the
table only, so the concentration chart beside it stays portfolio-wide and its shares still
add to 100%. Filtered counts were reconciled against both `outputs/csv/routes.csv` and the
database (SP origin: 21 routes / 3,029 late, low-rated; RJ destination: 6 / 1,045).

One gap remains, worth naming rather than hiding: seller IDs are opaque hashes, because the
source data carries no seller names.
