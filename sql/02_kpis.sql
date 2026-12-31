-- GENERATED from scripts/queries.py -- edit that file, not this one.
-- Run after sql/01_build.sql.  Every published figure comes from here.

-- =====================================================
-- headline
-- Portfolio-level KPIs over all delivered orders with a delivery date.
-- =====================================================
SELECT
  COUNT(*)                                                         AS delivered_orders,
  SUM(is_late)                                                     AS late_orders,
  ROUND(100.0*SUM(is_late=0)/COUNT(*), 2)                          AS on_time_rate,
  ROUND(AVG(CASE WHEN is_late=1 THEN delay_days END), 2)           AS avg_delay_days,
  SUM(review_score IS NOT NULL)                                    AS reviews,
  ROUND(100.0*SUM(is_low_rating)/SUM(review_score IS NOT NULL), 2) AS low_rating_rate,
  ROUND(AVG(review_score), 3)                                      AS avg_review_score,
  ROUND(100.0*SUM(late_dispatch)/SUM(late_dispatch IS NOT NULL),2) AS late_dispatch_rate,
  SUM(is_late=1 AND is_low_rating=1)                               AS late_low_rated
FROM fact_delivery;

-- =====================================================
-- rating_gap
-- KPI 'rating gap': low-rating rate of late orders minus that of on-time orders.
-- =====================================================
SELECT
  CASE is_late WHEN 1 THEN 'late' ELSE 'on_time' END               AS bucket,
  COUNT(*)                                                         AS orders,
  SUM(review_score IS NOT NULL)                                    AS reviews,
  ROUND(100.0*SUM(is_low_rating)/SUM(review_score IS NOT NULL), 2) AS low_rating_rate,
  ROUND(AVG(review_score), 3)                                      AS avg_review_score
FROM fact_delivery GROUP BY is_late ORDER BY is_late;

-- =====================================================
-- monthly
-- Q1. Monthly on-time and low-rating trend by purchase month, with a low-volume flag.
-- =====================================================
SELECT f.purchase_month                                            AS month,
  COUNT(*)                                                         AS orders,
  ROUND(100.0*SUM(f.is_late=0)/COUNT(*), 2)                        AS on_time_rate,
  ROUND(100.0*SUM(f.is_low_rating)/SUM(f.review_score IS NOT NULL),2) AS low_rating_rate,
  ROUND(AVG(CASE WHEN f.is_late=1 THEN f.delay_days END), 2)       AS avg_delay_days,
  m.is_low_volume                                                  AS low_volume
FROM fact_delivery f JOIN month_flag m ON m.purchase_month = f.purchase_month
GROUP BY f.purchase_month ORDER BY f.purchase_month;

-- =====================================================
-- delay_bands
-- Q2. Low-rating rate by delay band (FR4).
-- =====================================================
SELECT delay_band                                                  AS band,
  COUNT(*)                                                         AS orders,
  SUM(review_score IS NOT NULL)                                    AS reviews,
  ROUND(100.0*SUM(is_low_rating)/SUM(review_score IS NOT NULL), 2) AS low_rating_rate,
  ROUND(AVG(review_score), 2)                                      AS avg_review_score
FROM fact_delivery GROUP BY delay_band ORDER BY delay_band;

-- =====================================================
-- delay_curve
-- Q2. Day-by-day curve from 5 days early to 14 days late, to locate the breakpoint.
-- =====================================================
SELECT delay_days,
  COUNT(*)                                                         AS orders,
  SUM(review_score IS NOT NULL)                                    AS reviews,
  ROUND(100.0*SUM(is_low_rating)/SUM(review_score IS NOT NULL), 2) AS low_rating_rate,
  ROUND(AVG(review_score), 2)                                      AS avg_review_score
FROM fact_delivery WHERE delay_days BETWEEN -5 AND 14
GROUP BY delay_days ORDER BY delay_days;

-- =====================================================
-- stages
-- Q3/FR6. Average days in each stage, on-time vs late.
-- =====================================================
SELECT CASE is_late WHEN 1 THEN 'late' ELSE 'on_time' END          AS bucket,
  COUNT(*)                                                         AS orders,
  ROUND(AVG(approval_days), 2)                                     AS approval_days,
  ROUND(AVG(seller_days), 2)                                       AS seller_days,
  ROUND(AVG(carrier_days), 2)                                      AS carrier_days,
  ROUND(AVG(actual_days), 2)                                       AS total_days,
  ROUND(AVG(promised_days), 2)                                     AS promised_days
FROM fact_delivery GROUP BY is_late ORDER BY is_late;

-- =====================================================
-- blame
-- Q3. Of late orders, how many were dispatched on time (carrier's problem) vs late (seller's).
-- =====================================================
SELECT CASE late_dispatch WHEN 1 THEN 'dispatched_late' ELSE 'dispatched_on_time' END AS dispatch,
  COUNT(*)                                                         AS late_orders,
  ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM fact_delivery WHERE is_late=1 AND late_dispatch IS NOT NULL), 1) AS share_of_late,
  ROUND(AVG(delay_days), 2)                                        AS avg_delay_days,
  ROUND(AVG(seller_days), 2)                                       AS seller_days,
  ROUND(AVG(carrier_days), 2)                                      AS carrier_days
FROM fact_delivery WHERE is_late=1 AND late_dispatch IS NOT NULL
GROUP BY late_dispatch ORDER BY late_dispatch;

-- =====================================================
-- excess_stage
-- Q3. Extra days a late order spends in each stage versus the on-time average.
-- =====================================================
WITH base AS (SELECT AVG(approval_days) ad, AVG(seller_days) sd, AVG(carrier_days) cd
              FROM fact_delivery WHERE is_late=0)
SELECT ROUND(AVG(approval_days)-(SELECT ad FROM base), 2)          AS excess_approval_days,
       ROUND(AVG(seller_days) -(SELECT sd FROM base), 2)           AS excess_seller_days,
       ROUND(AVG(carrier_days)-(SELECT cd FROM base), 2)           AS excess_carrier_days
FROM fact_delivery WHERE is_late=1;

-- =====================================================
-- routes
-- Q4/FR5. Routes ranked by late, low-rated orders. Minimum 200 delivered orders.
-- =====================================================
SELECT route, seller_state, customer_state,
  COUNT(*)                                                         AS orders,
  SUM(is_late)                                                     AS late_orders,
  ROUND(100.0*SUM(is_late)/COUNT(*), 2)                            AS late_rate,
  ROUND(AVG(CASE WHEN is_late=1 THEN delay_days END), 2)           AS avg_delay_days,
  SUM(is_late=1 AND is_low_rating=1)                               AS late_low_rated,
  ROUND(100.0*SUM(is_low_rating)/SUM(review_score IS NOT NULL), 2) AS low_rating_rate,
  ROUND(AVG(promised_days)-AVG(actual_days), 2)                    AS avg_buffer_days
FROM fact_delivery WHERE route IS NOT NULL
GROUP BY route HAVING COUNT(*) >= 200
ORDER BY late_low_rated DESC;

-- =====================================================
-- sellers
-- Q4/FR5. Sellers ranked by late, low-rated orders. Minimum 50 delivered single-seller orders.
-- =====================================================
SELECT seller_id, seller_state,
  COUNT(*)                                                         AS orders,
  SUM(is_late)                                                     AS late_orders,
  ROUND(100.0*SUM(is_late)/COUNT(*), 2)                            AS late_rate,
  ROUND(100.0*AVG(late_dispatch), 2)                               AS late_dispatch_rate,
  ROUND(AVG(seller_days), 2)                                       AS seller_days,
  SUM(is_late=1 AND is_low_rating=1)                               AS late_low_rated,
  ROUND(AVG(review_score), 2)                                      AS avg_review_score
FROM fact_delivery WHERE n_sellers = 1
GROUP BY seller_id HAVING COUNT(*) >= 50
ORDER BY late_low_rated DESC;

-- =====================================================
-- categories
-- FR3. Categories by late rate. Minimum 500 delivered orders.
-- =====================================================
SELECT category,
  COUNT(*)                                                         AS orders,
  ROUND(100.0*SUM(is_late)/COUNT(*), 2)                            AS late_rate,
  ROUND(100.0*SUM(is_low_rating)/SUM(review_score IS NOT NULL), 2) AS low_rating_rate,
  SUM(is_late=1 AND is_low_rating=1)                               AS late_low_rated
FROM fact_delivery GROUP BY category HAVING COUNT(*) >= 500
ORDER BY late_rate DESC;

-- =====================================================
-- states
-- Q5. Promise versus reality by destination state (minimum 300 orders).
-- The average buffer is a weak guide, because a promise has to cover the slow tail of a
-- route, not its average. p90_actual_days is the time the slowest 10% of orders take, and
-- promise_minus_p90 is how far the promised date sits beyond that. A negative value means
-- the promised date does not even cover the slowest tenth of that state's deliveries.
-- =====================================================
WITH ranked AS (
  SELECT customer_state, actual_days,
         PERCENT_RANK() OVER (PARTITION BY customer_state ORDER BY actual_days) AS pr
  FROM fact_delivery WHERE actual_days IS NOT NULL
), p90 AS (
  SELECT customer_state, MIN(actual_days) AS p90_actual_days
  FROM ranked WHERE pr >= 0.9 GROUP BY customer_state
)
SELECT f.customer_state                                            AS state,
  COUNT(*)                                                         AS orders,
  ROUND(AVG(f.promised_days), 2)                                   AS promised_days,
  ROUND(AVG(f.actual_days), 2)                                     AS actual_days,
  ROUND(AVG(f.promised_days)-AVG(f.actual_days), 2)                AS buffer_days,
  ROUND(p.p90_actual_days, 2)                                      AS p90_actual_days,
  ROUND(AVG(f.promised_days) - p.p90_actual_days, 2)               AS promise_minus_p90,
  ROUND(100.0*SUM(f.is_late)/COUNT(*), 2)                          AS late_rate,
  ROUND(AVG(CASE WHEN f.is_late=1 THEN f.delay_days END), 2)       AS avg_delay_days
FROM fact_delivery f JOIN p90 p ON p.customer_state = f.customer_state
GROUP BY f.customer_state HAVING COUNT(*) >= 300
ORDER BY late_rate DESC;

-- =====================================================
-- adjusted_gap
-- Rigour check. The crude gap mixes in route and category differences.
-- This repeats the comparison inside each route x category stratum that has at least
-- 5 late and 5 on-time reviewed orders, then reweights the late arm to the on-time
-- case mix (direct standardisation). A gap that survives is not just case mix.
-- =====================================================
WITH s AS (
  SELECT route, category,
    SUM(is_late=0 AND review_score IS NOT NULL) AS n_on,
    SUM(is_late=0 AND is_low_rating=1)          AS low_on,
    SUM(is_late=1 AND review_score IS NOT NULL) AS n_lt,
    SUM(is_late=1 AND is_low_rating=1)          AS low_lt
  FROM fact_delivery WHERE route IS NOT NULL AND review_score IS NOT NULL
  GROUP BY route, category
  HAVING n_on >= 5 AND n_lt >= 5 AND (n_on + n_lt) >= 30
)
SELECT COUNT(*)                                                    AS strata,
  SUM(n_on + n_lt)                                                 AS orders_covered,
  ROUND(100.0*SUM(low_on)/SUM(n_on), 2)                            AS on_time_low_rate,
  ROUND(100.0*SUM(low_lt)/SUM(n_lt), 2)                            AS late_low_rate_crude,
  ROUND(100.0*SUM(1.0*low_lt/n_lt * n_on)/SUM(n_on), 2)            AS late_low_rate_adjusted,
  ROUND(100.0*SUM(1.0*low_lt/n_lt * n_on)/SUM(n_on)
      - 100.0*SUM(low_on)/SUM(n_on), 2)                            AS adjusted_gap_pp
FROM s;

-- =====================================================
-- concentration
-- How concentrated the damage is: cumulative share of late, low-rated orders by route.
-- =====================================================
WITH r AS (
  SELECT route, SUM(is_late=1 AND is_low_rating=1) AS n
  FROM fact_delivery WHERE route IS NOT NULL GROUP BY route
), ranked AS (
  SELECT route, n, ROW_NUMBER() OVER (ORDER BY n DESC) AS rk,
         SUM(n) OVER (ORDER BY n DESC ROWS UNBOUNDED PRECEDING) AS cum,
         (SELECT SUM(n) FROM r) AS total
  FROM r
)
SELECT rk, route, n AS late_low_rated, cum AS cumulative,
       ROUND(100.0*cum/total, 1) AS cumulative_pct
FROM ranked WHERE rk <= 20 ORDER BY rk;

-- =====================================================
-- coverage
-- Scope accounting: orders excluded from the analysis and why (BRD: report, do not hide).
-- =====================================================
SELECT reason, orders FROM excluded_orders ORDER BY orders DESC;

-- =====================================================
-- quality
-- Data-quality facts that qualify every number above.
-- =====================================================
SELECT
  (SELECT COUNT(*) FROM orders)                                                      AS source_orders,
  (SELECT COUNT(*) FROM fact_delivery)                                               AS analysed_orders,
  (SELECT COUNT(*) FROM fact_delivery WHERE review_score IS NULL)                    AS delivered_without_review,
  (SELECT COUNT(*) FROM (SELECT order_id FROM order_reviews GROUP BY order_id HAVING COUNT(*)>1)) AS orders_with_duplicate_reviews,
  (SELECT COUNT(*) FROM (SELECT review_id FROM order_reviews GROUP BY review_id HAVING COUNT(*)>1)) AS review_ids_reused,
  (SELECT COUNT(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id=o.order_id)) AS orders_without_items,
  (SELECT COUNT(*) FROM fact_delivery WHERE n_sellers > 1)                           AS multi_seller_orders,
  (SELECT COUNT(*) FROM fact_delivery WHERE seller_days IS NULL)                     AS unusable_seller_stage,
  (SELECT COUNT(*) FROM fact_delivery WHERE carrier_days IS NULL)                    AS unusable_carrier_stage,
  (SELECT MIN(order_purchase_timestamp) FROM orders)                                 AS first_purchase,
  (SELECT MAX(order_purchase_timestamp) FROM orders)                                 AS last_purchase;

-- =====================================================
-- text_blame
-- What 1-2 star reviewers actually complain about, late versus on time.
-- If delay drives the rating, late low-ratings should blame delivery far more AND blame
-- the product no more. Portuguese text, matched on an accent-stripped lexicon.
-- =====================================================
SELECT CASE is_late WHEN 1 THEN 'late' ELSE 'on_time' END        AS bucket,
  COUNT(*)                                                       AS low_rated_with_text,
  SUM(mentions_delivery)                                         AS blames_delivery,
  SUM(mentions_product)                                          AS blames_product,
  SUM(claims_non_receipt)                                        AS says_never_arrived,
  ROUND(100.0*AVG(mentions_delivery), 2)                         AS pct_blames_delivery,
  ROUND(100.0*AVG(mentions_product), 2)                          AS pct_blames_product,
  ROUND(100.0*AVG(claims_non_receipt), 2)                        AS pct_says_never_arrived
FROM text_evidence WHERE is_low_rating = 1
GROUP BY is_late ORDER BY is_late;

-- =====================================================
-- text_placebo
-- Placebo. The same lexicon on 4-5 star reviews. Product complaints should
-- be equally rare for late and on-time orders: if they are, the lexicon is picking up what
-- people complain about, not merely how angry they are.
-- =====================================================
SELECT CASE is_late WHEN 1 THEN 'late' ELSE 'on_time' END        AS bucket,
  COUNT(*)                                                       AS high_rated_with_text,
  ROUND(100.0*AVG(mentions_delivery), 2)                         AS pct_mentions_delivery,
  ROUND(100.0*AVG(mentions_product), 2)                          AS pct_mentions_product
FROM text_evidence WHERE review_score >= 4
GROUP BY is_late ORDER BY is_late;

-- =====================================================
-- policy_frontier
-- Counterfactual (sql/03_policy.sql). Promise dates set from each route's
-- own delivery distribution, fitted on orders purchased before 2018 and evaluated only on 2018
-- orders. The policy moves the promise, never the parcel. predicted_low_rating_rate applies the
-- delay-to-rating response learned on the training period to each policy's delay distribution;
-- its accuracy is checkable against observed_low_rating_rate on the row for the rule actually
-- in use.
-- =====================================================
SELECT policy, test_orders, avg_promised_days, extra_days_quoted, on_time_rate,
  predicted_low_rating_rate, observed_low_rating_rate,
  ROUND(predicted_low_rating_rate
      - (SELECT predicted_low_rating_rate FROM policy_results WHERE policy LIKE 'actual%'), 2)
                                                                 AS low_rating_change_pp,
  CAST(ROUND(test_orders * (predicted_low_rating_rate
      - (SELECT predicted_low_rating_rate FROM policy_results WHERE policy LIKE 'actual%'))/100.0)
       AS INTEGER)                                               AS low_rated_orders_change
FROM policy_results ORDER BY avg_promised_days;

-- =====================================================
-- delay_response_train
-- The delay-to-rating response the simulation uses, learned only on
-- orders purchased before 2018.
-- =====================================================
SELECT band, n AS orders, ROUND(100.0*low_rate, 2) AS low_rating_rate
FROM rate_by_delay ORDER BY band;
