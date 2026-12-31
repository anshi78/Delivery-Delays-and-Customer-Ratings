-- =====================================================================
-- Build the analysis layer.  Depends only on the nine raw tables.
-- Rerunnable: every object is dropped and rebuilt.
--
-- Decisions recorded here (see README for the reasoning):
--   D1  "Late" compares DATES, not timestamps. order_estimated_delivery_date
--       always carries a 00:00:00 time, so a parcel handed over at 14:00 on
--       the promised day is on time, not 14 hours late.
--   D2  One review per order: the latest by review_creation_date, then
--       review_answer_timestamp, then review_id. 547 orders had more than one.
--   D3  Seller and route figures use single-seller orders only (97.9% of
--       orders with items); a multi-seller order cannot be attributed.
--   D4  Stage durations are set to NULL when the source timestamps are out
--       of sequence, rather than recorded as negative days.
-- =====================================================================

DROP TABLE IF EXISTS review_dedup;
CREATE TABLE review_dedup AS
SELECT order_id, review_id, CAST(review_score AS INTEGER) AS review_score,
       review_creation_date, review_answer_timestamp
FROM (
  SELECT r.*,
         ROW_NUMBER() OVER (
           PARTITION BY r.order_id
           ORDER BY r.review_creation_date DESC,
                    r.review_answer_timestamp DESC,
                    r.review_id DESC) AS rn
  FROM order_reviews r
)
WHERE rn = 1;
CREATE UNIQUE INDEX ix_rdedup ON review_dedup(order_id);

-- One row per order: its single seller (where it has one), category and route.
DROP TABLE IF EXISTS order_attr;
CREATE TABLE order_attr AS
SELECT
  i.order_id,
  COUNT(*)                        AS n_items,
  COUNT(DISTINCT i.seller_id)     AS n_sellers,
  MIN(i.seller_id)                AS seller_id_single,
  SUM(CAST(i.price AS REAL))      AS order_value,
  SUM(CAST(i.freight_value AS REAL)) AS freight_value,
  MIN(i.shipping_limit_date)      AS first_shipping_limit,
  MAX(i.shipping_limit_date)      AS last_shipping_limit
FROM order_items i
GROUP BY i.order_id;
CREATE UNIQUE INDEX ix_oattr ON order_attr(order_id);

-- Dominant category of an order = category of its highest-priced item.
DROP TABLE IF EXISTS order_category;
CREATE TABLE order_category AS
SELECT order_id, category_en FROM (
  SELECT i.order_id,
         COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category_en,
         ROW_NUMBER() OVER (PARTITION BY i.order_id
                            ORDER BY CAST(i.price AS REAL) DESC, i.order_item_id) AS rn
  FROM order_items i
  LEFT JOIN products p ON p.product_id = i.product_id
  LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
) WHERE rn = 1;
CREATE UNIQUE INDEX ix_ocat ON order_category(order_id);

-- =====================================================================
-- fact_delivery : one row per DELIVERED order with a delivery date.
-- =====================================================================
DROP TABLE IF EXISTS fact_delivery;
CREATE TABLE fact_delivery AS
SELECT
  o.order_id,
  o.customer_id,
  c.customer_state,
  s.seller_state,
  a.seller_id_single                                   AS seller_id,
  a.n_sellers,
  a.n_items,
  a.order_value,
  a.freight_value,
  oc.category_en                                       AS category,
  CASE WHEN a.n_sellers = 1 AND s.seller_state IS NOT NULL
       THEN s.seller_state || ' -> ' || c.customer_state END AS route,
  o.order_purchase_timestamp,
  substr(o.order_purchase_timestamp,1,7)               AS purchase_month,
  o.order_approved_at,
  o.order_delivered_carrier_date,
  o.order_delivered_customer_date,
  o.order_estimated_delivery_date,
  substr(o.order_delivered_customer_date,1,7)          AS delivery_month,

  -- D1: whole-day comparison
  CAST(julianday(date(o.order_delivered_customer_date))
     - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) AS delay_days,
  CASE WHEN date(o.order_delivered_customer_date)
          > date(o.order_estimated_delivery_date) THEN 1 ELSE 0 END AS is_late,

  -- promise and actual lead times, in days
  ROUND(julianday(date(o.order_estimated_delivery_date))
      - julianday(date(o.order_purchase_timestamp)), 2)             AS promised_days,
  ROUND(julianday(o.order_delivered_customer_date)
      - julianday(o.order_purchase_timestamp), 2)                   AS actual_days,

  -- D4: stage split, NULL when timestamps are out of sequence
  CASE WHEN o.order_approved_at >= o.order_purchase_timestamp
       THEN ROUND(julianday(o.order_approved_at)
                - julianday(o.order_purchase_timestamp), 3) END     AS approval_days,
  CASE WHEN o.order_delivered_carrier_date >= o.order_approved_at
       THEN ROUND(julianday(o.order_delivered_carrier_date)
                - julianday(o.order_approved_at), 3) END            AS seller_days,
  CASE WHEN o.order_delivered_customer_date >= o.order_delivered_carrier_date
       THEN ROUND(julianday(o.order_delivered_customer_date)
                - julianday(o.order_delivered_carrier_date), 3) END AS carrier_days,

  -- late dispatch: handed to the carrier after the seller's shipping limit
  CASE WHEN o.order_delivered_carrier_date IS NULL
            OR a.last_shipping_limit IS NULL THEN NULL
       WHEN o.order_delivered_carrier_date > a.last_shipping_limit THEN 1
       ELSE 0 END                                                   AS late_dispatch,

  r.review_score,
  CASE WHEN r.review_score IS NULL THEN NULL
       WHEN r.review_score <= 2 THEN 1 ELSE 0 END                   AS is_low_rating,

  -- delay bands used for the rating-vs-delay curve
  CASE
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <= -15 THEN '01: 15+ days early'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <=  -8 THEN '02: 8-14 days early'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <=  -4 THEN '03: 4-7 days early'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <=  -1 THEN '04: 1-3 days early'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) =    0 THEN '05: on the promised day'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <=   2 THEN '06: 1-2 days late'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <=   5 THEN '07: 3-5 days late'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <=  10 THEN '08: 6-10 days late'
    WHEN CAST(julianday(date(o.order_delivered_customer_date))
            - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) <=  20 THEN '09: 11-20 days late'
    ELSE '10: 21+ days late'
  END AS delay_band

FROM orders o
JOIN customers c  ON c.customer_id = o.customer_id
LEFT JOIN order_attr a ON a.order_id = o.order_id
LEFT JOIN sellers s    ON s.seller_id = a.seller_id_single AND a.n_sellers = 1
LEFT JOIN order_category oc ON oc.order_id = o.order_id
LEFT JOIN review_dedup r    ON r.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL;

CREATE UNIQUE INDEX ix_fact ON fact_delivery(order_id);
CREATE INDEX ix_fact_seller ON fact_delivery(seller_id);
CREATE INDEX ix_fact_route  ON fact_delivery(route);
CREATE INDEX ix_fact_month  ON fact_delivery(purchase_month);

-- Orders excluded from fact_delivery, reported rather than hidden (BRD scope).
DROP TABLE IF EXISTS excluded_orders;
CREATE TABLE excluded_orders AS
SELECT order_status AS reason, COUNT(*) AS orders
FROM orders WHERE order_status <> 'delivered' GROUP BY order_status
UNION ALL
SELECT 'delivered but no delivery date', COUNT(*) FROM orders
WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL;

-- Month completeness flag for the trend (user story: mark incomplete months).
DROP TABLE IF EXISTS month_flag;
CREATE TABLE month_flag AS
WITH m AS (SELECT purchase_month, COUNT(*) AS orders FROM fact_delivery GROUP BY 1)
SELECT purchase_month, orders,
       CASE WHEN orders < 0.20 * (SELECT MAX(orders) FROM m) THEN 1 ELSE 0 END AS is_low_volume
FROM m;
