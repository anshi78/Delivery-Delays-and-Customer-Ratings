-- =====================================================================
-- Counterfactual: what if promise dates were set from each route's own
-- distribution instead of a flat national rule?
--
-- The finding behind this: the late rate tracks whether the promise covers
-- a route's SLOW TAIL (corr -0.94), not how many spare days it carries
-- (corr -0.70). So the policy sets the promise at a high percentile of the
-- route's own delivery time.
--
-- METHOD. The policy is fitted on orders purchased before 2018-01-01 and
-- evaluated only on orders purchased from 2018-01-01. Fitting and judging on
-- the same orders would grade the policy on the data that defined it.
--
-- The policy changes the PROMISE, never the parcel: actual delivery times are
-- left exactly as they happened. Only whether an order counts as late moves.
-- =====================================================================

DROP TABLE IF EXISTS policy_base;
CREATE TABLE policy_base AS
SELECT
  order_id,
  COALESCE(route, 'state:' || customer_state)        AS route_key,
  customer_state,
  CAST(julianday(date(order_delivered_customer_date))
     - julianday(date(order_purchase_timestamp)) AS INTEGER) AS actual_cal_days,
  CAST(promised_days AS INTEGER)                     AS promised_cal_days,
  delay_days, is_late, is_low_rating, review_score,
  CASE WHEN order_purchase_timestamp < '2018-01-01' THEN 'train' ELSE 'test' END AS split
FROM fact_delivery;

CREATE INDEX ix_pb ON policy_base(route_key, split);

-- ---- quantiles of actual delivery time, fitted on TRAIN only -------------
DROP TABLE IF EXISTS q_route;
CREATE TABLE q_route AS
WITH r AS (
  SELECT route_key, actual_cal_days,
         PERCENT_RANK() OVER (PARTITION BY route_key ORDER BY actual_cal_days) AS pr,
         COUNT(*)      OVER (PARTITION BY route_key)                           AS n
  FROM policy_base WHERE split = 'train'
)
SELECT route_key, n,
  MIN(CASE WHEN pr >= 0.85 THEN actual_cal_days END) AS p85,
  MIN(CASE WHEN pr >= 0.90 THEN actual_cal_days END) AS p90,
  MIN(CASE WHEN pr >= 0.92 THEN actual_cal_days END) AS p92,
  MIN(CASE WHEN pr >= 0.93 THEN actual_cal_days END) AS p93,
  MIN(CASE WHEN pr >= 0.95 THEN actual_cal_days END) AS p95
FROM r GROUP BY route_key, n;

DROP TABLE IF EXISTS q_state;
CREATE TABLE q_state AS
WITH r AS (
  SELECT customer_state, actual_cal_days,
         PERCENT_RANK() OVER (PARTITION BY customer_state ORDER BY actual_cal_days) AS pr,
         COUNT(*)      OVER (PARTITION BY customer_state)                           AS n
  FROM policy_base WHERE split = 'train'
)
SELECT customer_state, n,
  MIN(CASE WHEN pr >= 0.85 THEN actual_cal_days END) AS p85,
  MIN(CASE WHEN pr >= 0.90 THEN actual_cal_days END) AS p90,
  MIN(CASE WHEN pr >= 0.92 THEN actual_cal_days END) AS p92,
  MIN(CASE WHEN pr >= 0.93 THEN actual_cal_days END) AS p93,
  MIN(CASE WHEN pr >= 0.95 THEN actual_cal_days END) AS p95
FROM r GROUP BY customer_state, n;

DROP TABLE IF EXISTS q_global;
CREATE TABLE q_global AS
WITH r AS (
  SELECT actual_cal_days, PERCENT_RANK() OVER (ORDER BY actual_cal_days) AS pr
  FROM policy_base WHERE split = 'train'
)
SELECT MIN(CASE WHEN pr >= 0.85 THEN actual_cal_days END) AS p85,
       MIN(CASE WHEN pr >= 0.90 THEN actual_cal_days END) AS p90,
       MIN(CASE WHEN pr >= 0.92 THEN actual_cal_days END) AS p92,
  MIN(CASE WHEN pr >= 0.93 THEN actual_cal_days END) AS p93,
       MIN(CASE WHEN pr >= 0.95 THEN actual_cal_days END) AS p95
FROM r;

-- A route needs 50 train orders to set its own promise; otherwise the state's,
-- otherwise the national one. Without a floor a two-order route would set a
-- promise from two numbers.
DROP TABLE IF EXISTS policy_test;
CREATE TABLE policy_test AS
SELECT b.*,
  COALESCE(CASE WHEN qr.n >= 50 THEN qr.p85 END, CASE WHEN qs.n >= 50 THEN qs.p85 END, g.p85) AS promise_p85,
  COALESCE(CASE WHEN qr.n >= 50 THEN qr.p90 END, CASE WHEN qs.n >= 50 THEN qs.p90 END, g.p90) AS promise_p90,
  COALESCE(CASE WHEN qr.n >= 50 THEN qr.p92 END, CASE WHEN qs.n >= 50 THEN qs.p92 END, g.p92) AS promise_p92,
  COALESCE(CASE WHEN qr.n >= 50 THEN qr.p93 END, CASE WHEN qs.n >= 50 THEN qs.p93 END, g.p93) AS promise_p93,
  COALESCE(CASE WHEN qr.n >= 50 THEN qr.p95 END, CASE WHEN qs.n >= 50 THEN qs.p95 END, g.p95) AS promise_p95,
  CASE WHEN qr.n >= 50 THEN 'route' WHEN qs.n >= 50 THEN 'state' ELSE 'national' END AS promise_source
FROM policy_base b
LEFT JOIN q_route qr ON qr.route_key = b.route_key
LEFT JOIN q_state qs ON qs.customer_state = b.customer_state
CROSS JOIN q_global g
WHERE b.split = 'test';

-- ---- how ratings respond to a missed promise, learned on TRAIN only ------
DROP TABLE IF EXISTS rate_by_delay;
CREATE TABLE rate_by_delay AS
SELECT
  CASE WHEN delay_days <= -4 THEN 'a: 4+ early' WHEN delay_days <= -1 THEN 'b: 1-3 early'
       WHEN delay_days  =  0 THEN 'c: on the day' WHEN delay_days <= 2 THEN 'd: 1-2 late'
       WHEN delay_days <=  5 THEN 'e: 3-5 late'  WHEN delay_days <= 10 THEN 'f: 6-10 late'
       WHEN delay_days <= 20 THEN 'g: 11-20 late' ELSE 'h: 21+ late' END AS band,
  COUNT(*) AS n, AVG(is_low_rating) AS low_rate
FROM policy_base
WHERE split = 'train' AND review_score IS NOT NULL
GROUP BY band;

-- ---- evaluate each policy on TEST ---------------------------------------
DROP TABLE IF EXISTS policy_results;
CREATE TABLE policy_results AS
WITH sim AS (
  SELECT order_id, is_low_rating, review_score, promised_cal_days, actual_cal_days,
         'actual (flat rule in use)' AS policy, promised_cal_days AS promise, delay_days AS d
  FROM policy_test
  UNION ALL
  SELECT order_id, is_low_rating, review_score, promised_cal_days, actual_cal_days,
         'route p85', promise_p85, actual_cal_days - promise_p85 FROM policy_test
  UNION ALL
  SELECT order_id, is_low_rating, review_score, promised_cal_days, actual_cal_days,
         'route p90', promise_p90, actual_cal_days - promise_p90 FROM policy_test
  UNION ALL
  SELECT order_id, is_low_rating, review_score, promised_cal_days, actual_cal_days,
         'route p92', promise_p92, actual_cal_days - promise_p92 FROM policy_test
  UNION ALL
  SELECT order_id, is_low_rating, review_score, promised_cal_days, actual_cal_days,
         'route p93', promise_p93, actual_cal_days - promise_p93 FROM policy_test
  UNION ALL
  SELECT order_id, is_low_rating, review_score, promised_cal_days, actual_cal_days,
         'route p95', promise_p95, actual_cal_days - promise_p95 FROM policy_test
), banded AS (
  SELECT sim.*,
    CASE WHEN d <= -4 THEN 'a: 4+ early' WHEN d <= -1 THEN 'b: 1-3 early'
         WHEN d  =  0 THEN 'c: on the day' WHEN d <= 2 THEN 'd: 1-2 late'
         WHEN d <=  5 THEN 'e: 3-5 late'  WHEN d <= 10 THEN 'f: 6-10 late'
         WHEN d <= 20 THEN 'g: 11-20 late' ELSE 'h: 21+ late' END AS band
  FROM sim
)
SELECT b.policy,
  COUNT(*)                                              AS test_orders,
  ROUND(100.0*SUM(b.d <= 0)/COUNT(*), 2)                AS on_time_rate,
  ROUND(AVG(b.promise), 2)                              AS avg_promised_days,
  ROUND(AVG(b.promise) - AVG(b.promised_cal_days), 2)   AS extra_days_quoted,
  ROUND(AVG(b.actual_cal_days), 2)                      AS avg_actual_days,
  ROUND(100.0*AVG(r.low_rate), 2)                       AS predicted_low_rating_rate,
  ROUND(100.0*AVG(CASE WHEN b.review_score IS NOT NULL THEN b.is_low_rating END), 2) AS observed_low_rating_rate
FROM banded b JOIN rate_by_delay r ON r.band = b.band
GROUP BY b.policy ORDER BY b.policy;
