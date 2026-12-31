-- Data quality checks. Run before trusting any KPI.
.headers on
.mode column

SELECT '--- order status breakdown ---' AS check_;
SELECT order_status, COUNT(*) AS orders,
       ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM orders),2) AS pct
FROM orders GROUP BY order_status ORDER BY orders DESC;

SELECT '--- missing dates among delivered orders ---' AS check_;
SELECT COUNT(*) AS delivered_orders,
       SUM(order_delivered_customer_date IS NULL) AS no_customer_date,
       SUM(order_delivered_carrier_date  IS NULL) AS no_carrier_date,
       SUM(order_approved_at             IS NULL) AS no_approved_date,
       SUM(order_estimated_delivery_date IS NULL) AS no_estimate
FROM orders WHERE order_status = 'delivered';

SELECT '--- non-delivered orders that nonetheless have a customer delivery date ---' AS check_;
SELECT order_status, COUNT(*) AS n
FROM orders
WHERE order_status <> 'delivered' AND order_delivered_customer_date IS NOT NULL
GROUP BY order_status;

SELECT '--- duplicate reviews per order ---' AS check_;
SELECT reviews_per_order, COUNT(*) AS orders
FROM (SELECT order_id, COUNT(*) AS reviews_per_order FROM order_reviews GROUP BY order_id)
GROUP BY reviews_per_order ORDER BY reviews_per_order;

SELECT '--- duplicate review_id values (same review on several orders) ---' AS check_;
SELECT COUNT(*) AS review_ids_used_more_than_once
FROM (SELECT review_id FROM order_reviews GROUP BY review_id HAVING COUNT(*) > 1);

SELECT '--- delivered orders with no review at all ---' AS check_;
SELECT COUNT(*) AS delivered_without_review
FROM orders o
WHERE o.order_status = 'delivered'
  AND NOT EXISTS (SELECT 1 FROM order_reviews r WHERE r.order_id = o.order_id);

SELECT '--- sellers per order (affects route / seller attribution) ---' AS check_;
SELECT sellers_per_order, COUNT(*) AS orders
FROM (SELECT order_id, COUNT(DISTINCT seller_id) AS sellers_per_order
      FROM order_items GROUP BY order_id)
GROUP BY sellers_per_order ORDER BY sellers_per_order;

SELECT '--- orders with no items / no customer row ---' AS check_;
SELECT
  (SELECT COUNT(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id=o.order_id)) AS orders_without_items,
  (SELECT COUNT(*) FROM orders o LEFT JOIN customers c ON c.customer_id=o.customer_id WHERE c.customer_id IS NULL) AS orders_without_customer,
  (SELECT COUNT(*) FROM order_items i LEFT JOIN sellers s ON s.seller_id=i.seller_id WHERE s.seller_id IS NULL) AS items_without_seller,
  (SELECT COUNT(*) FROM order_items i LEFT JOIN products p ON p.product_id=i.product_id WHERE p.product_id IS NULL) AS items_without_product;

SELECT '--- products with no category name ---' AS check_;
SELECT SUM(product_category_name IS NULL) AS products_missing_category, COUNT(*) AS products FROM products;

SELECT '--- date coverage ---' AS check_;
SELECT MIN(order_purchase_timestamp) AS first_purchase, MAX(order_purchase_timestamp) AS last_purchase,
       MIN(order_delivered_customer_date) AS first_delivery, MAX(order_delivered_customer_date) AS last_delivery
FROM orders;

SELECT '--- impossible sequences (delivered before carrier, or before purchase) ---' AS check_;
SELECT
  SUM(order_delivered_customer_date < order_delivered_carrier_date) AS delivered_before_carrier,
  SUM(order_delivered_customer_date < order_purchase_timestamp)     AS delivered_before_purchase,
  SUM(order_delivered_carrier_date  < order_approved_at)            AS carrier_before_approval
FROM orders WHERE order_status='delivered';
